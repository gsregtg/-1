from flask import Blueprint, request, jsonify, current_app, Response, stream_with_context
from ..models import Document, db
from ..services.neo4j_service import Neo4jService
from flask_jwt_extended import jwt_required, get_jwt
import os
import json
import time
from werkzeug.utils import secure_filename
import fitz # PyMuPDF

bp = Blueprint('kg', __name__, url_prefix='/api/kg')

def admin_required():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return False
    return True

import uuid

@bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_document():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    # Check for multiple files
    print(f"DEBUG: request.files keys: {request.files.keys()}")
    if 'files' not in request.files:
        print("DEBUG: 'files' not in request.files")
        return jsonify({"msg": "No files part"}), 400
        
    files = request.files.getlist('files')
    print(f"DEBUG: files list length: {len(files)}")
    if not files or files[0].filename == '':
         return jsonify({"msg": "No selected files"}), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
        
    uploaded_ids = []
    errors = []
    
    for file in files:
        if file.filename == '':
            continue
            
        try:
            # Use UUID to ensure safe filename and avoid encoding issues
            original_filename = file.filename
            ext = os.path.splitext(original_filename)[1]
            filename = str(uuid.uuid4()) + ext
            
            filepath = os.path.join(upload_folder, filename)
            
            file.save(filepath)
            
            # Store original filename in DB
            new_doc = Document(filename=original_filename, filepath=filepath)
            db.session.add(new_doc)
            db.session.commit() # Commit each one to get ID
            uploaded_ids.append(new_doc.id)
            
        except Exception as e:
            print(f"Upload error for {file.filename}: {e}")
            errors.append(f"{file.filename}: {str(e)}")
            db.session.rollback()

    if uploaded_ids:
        msg = f"Successfully uploaded {len(uploaded_ids)} files."
        if errors:
            msg += f" Failed: {len(errors)}"
        return jsonify({"msg": msg, "ids": uploaded_ids, "errors": errors}), 201
    else:
        return jsonify({"msg": "All uploads failed", "errors": errors}), 500

from ..services.llm_service import LLMService

@bp.route('/documents', methods=['DELETE'])
@jwt_required()
def bulk_delete_documents():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    data = request.get_json()
    doc_ids = data.get('doc_ids', [])
    
    if not doc_ids:
        return jsonify({"msg": "No document IDs provided"}), 400
        
    # Ensure doc_ids are integers
    try:
        doc_ids = [int(i) for i in doc_ids]
    except ValueError:
        return jsonify({"msg": "Invalid doc_ids format"}), 400
        
    docs = Document.query.filter(Document.id.in_(doc_ids)).all()
    deleted_count = 0
    
    for doc in docs:
        try:
            # 1. Delete from Neo4j KG
            if doc.processed:
                Neo4jService.delete_document_kg(doc.filename)
                
            # 2. Delete from filesystem
            if os.path.exists(doc.filepath):
                try:
                    os.remove(doc.filepath)
                except Exception as e:
                    print(f"Error deleting file {doc.filepath}: {e}")
                    
            # 3. Delete from DB
            db.session.delete(doc)
            deleted_count += 1
        except Exception as e:
            print(f"Error deleting doc {doc.id}: {e}")
            
    db.session.commit()
    
    return jsonify({"msg": f"Successfully deleted {deleted_count} documents"})

@bp.route('/documents/<int:doc_id>/content', methods=['GET'])
@jwt_required()
def get_document_content(doc_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    doc = Document.query.get_or_404(doc_id)
    
    if not os.path.exists(doc.filepath):
        return jsonify({"msg": "File not found on server"}), 404
        
    try:
        text = ""
        with fitz.open(doc.filepath) as pdf_doc:
            # Limit to first 50 pages for preview/summary to avoid huge payload
            for page_num, page in enumerate(pdf_doc):
                if page_num > 50: break
                text += page.get_text()
        return jsonify({"content": text})
    except Exception as e:
        return jsonify({"msg": f"Error reading file: {str(e)}"}), 500

@bp.route('/documents/<int:doc_id>/summarize', methods=['POST'])
@jwt_required()
def summarize_document(doc_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    doc = Document.query.get_or_404(doc_id)
    
    # If summary already exists and not forced, return it?
    # Usually user clicks "Generate" so they want to generate it.
    
    if not os.path.exists(doc.filepath):
        return jsonify({"msg": "File not found"}), 404
        
    try:
        # Read text from file
        text = ""
        with fitz.open(doc.filepath) as pdf_doc:
            # Limit pages for summary
            for page_num, page in enumerate(pdf_doc):
                if page_num > 50: break
                text += page.get_text()
                
        if not text:
             return jsonify({"msg": "No text extracted from document"}), 400

        summary = LLMService.summarize_text(text)
        
        # Save to DB
        doc.summary = summary
        db.session.commit()
        
        return jsonify({"summary": summary})
        
    except Exception as e:
        return jsonify({"msg": f"Summary generation failed: {str(e)}"}), 500

@bp.route('/graph', methods=['DELETE'])
@jwt_required()
def clear_knowledge_graph():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    success = Neo4jService.clear_graph()
    
    if success:
        # Also reset processed status of all documents
        try:
            docs = Document.query.filter_by(processed=True).all()
            for doc in docs:
                doc.processed = False
            db.session.commit()
            return jsonify({"msg": "Knowledge Graph cleared successfully"})
        except Exception as e:
             return jsonify({"msg": f"Graph cleared but DB update failed: {str(e)}"}), 500
    else:
        return jsonify({"msg": "Failed to clear Knowledge Graph"}), 500

@bp.route('/documents/<int:doc_id>', methods=['DELETE'])
@jwt_required()
def delete_document(doc_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    doc = Document.query.get_or_404(doc_id)
    
    # 1. Delete from Neo4j KG
    if doc.processed:
        Neo4jService.delete_document_kg(doc.filename)
        
    # 2. Delete from filesystem
    if os.path.exists(doc.filepath):
        try:
            os.remove(doc.filepath)
        except Exception as e:
            print(f"Error deleting file {doc.filepath}: {e}")
            # Continue to delete DB record even if file delete fails (or maybe it was already gone)
            
    # 3. Delete from DB
    db.session.delete(doc)
    db.session.commit()
    
    return jsonify({"msg": "Document deleted successfully"})

@bp.route('/build', methods=['POST'])
@jwt_required()
def build_kg():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    data = request.get_json()
    build_type = data.get('type') # 'full' or 'incremental'
    doc_ids = data.get('doc_ids', [])
    
    # Ensure doc_ids are integers
    if doc_ids:
        try:
            doc_ids = [int(i) for i in doc_ids]
        except ValueError:
             return jsonify({"msg": "Invalid doc_ids format"}), 400
    
    print(f"Build Request: type={build_type}, ids={doc_ids}")

    if build_type == 'full':
        docs = Document.query.all()
    elif build_type == 'incremental':
        if not doc_ids:
            return jsonify({"msg": "No documents selected for incremental build"}), 400
        docs = Document.query.filter(Document.id.in_(doc_ids)).all()
    else:
        return jsonify({"msg": "Invalid build type"}), 400
        
    print(f"DEBUG: Found {len(docs)} documents to process.")
    
    # Store IDs to avoid session detachment issues during iteration
    doc_ids_to_process = [d.id for d in docs]

    def generate():
        total = len(doc_ids_to_process)
        print(f"DEBUG: Starting generation for {total} docs")
        if total == 0:
            yield json.dumps({"progress": 100, "message": "No documents to process", "status": "completed"}) + "\n"
            return

        count = 0
        for i, doc_id in enumerate(doc_ids_to_process):
            # Re-fetch document to ensure it is attached to the current session
            # especially after commits in previous iterations
            doc = db.session.get(Document, doc_id)
            if not doc:
                print(f"DEBUG: Document {doc_id} not found during processing")
                continue
                
            print(f"DEBUG: Processing {i+1}/{total}: {doc.filename}")
            try:
                # Extract text from PDF
                text = ""
                try:
                    with fitz.open(doc.filepath) as pdf_doc:
                        # Limit to first 20 pages to avoid timeout in demo
                        for page_num, page in enumerate(pdf_doc):
                            if page_num > 20: break
                            text += page.get_text()
                except Exception as e:
                    print(f"Error reading PDF {doc.filepath}: {e}")
                    text = ""

                if not text:
                    yield json.dumps({
                        "status": "error", 
                        "message": f"Empty or unreadable PDF: {doc.filename}"
                    }) + "\n"
                    continue

                # Real build using LLM
                # Add delay to avoid rate limiting
                time.sleep(2)
                
                success = Neo4jService.build_kg_from_text(text, doc.filename)
                
                if success:
                    doc.processed = True
                    db.session.commit()
                    
                    count += 1
                    progress = int(((i + 1) / total) * 100)
                    yield json.dumps({
                        "progress": progress, 
                        "message": f"Processed {doc.filename} ({i+1}/{total})", 
                        "status": "processing"
                    }) + "\n"
                else:
                    yield json.dumps({
                        "status": "error", 
                        "message": f"Failed to extract knowledge from {doc.filename}. LLM might have failed."
                    }) + "\n"
                    
            except Exception as e:
                yield json.dumps({
                    "status": "error", 
                    "message": f"Failed {doc.filename}: {str(e)}"
                }) + "\n"
            
        yield json.dumps({
            "progress": 100, 
            "message": f"Completed. Processed {count}/{total} documents successfully.", 
            "status": "completed"
        }) + "\n"

    return Response(stream_with_context(generate()), mimetype='application/json')


@bp.route('/graph', methods=['GET'])
@jwt_required()
def get_graph():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    limit = request.args.get('limit', 100, type=int)
    try:
        data = Neo4jService.get_graph_data(limit)
        return jsonify(data)
    except Exception as e:
        return jsonify({"msg": str(e)}), 500

@bp.route('/documents', methods=['GET'])
@jwt_required()
def list_documents():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    docs = Document.query.all()
    return jsonify([d.to_dict() for d in docs])
