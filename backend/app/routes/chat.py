from flask import Blueprint, request, jsonify
from ..services.llm_service import LLMService
from ..models import db, ChatSession, ChatMessage
from flask_jwt_extended import jwt_required, get_jwt_identity

bp = Blueprint('chat', __name__, url_prefix='/api/chat')

@bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    user_id = get_jwt_identity()
    # Assuming user_id is integer from int(user.id) or similar. 
    # If get_jwt_identity() returns str, we might need to cast if DB uses int.
    # Based on auth.py, identity is str(user.id).
    
    sessions = ChatSession.query.filter_by(user_id=user_id).order_by(ChatSession.updated_at.desc()).all()
    return jsonify([s.to_dict() for s in sessions])

@bp.route('/sessions', methods=['POST'])
@jwt_required()
def create_session():
    user_id = get_jwt_identity()
    session = ChatSession(user_id=user_id, title="New Chat")
    db.session.add(session)
    db.session.commit()
    return jsonify(session.to_dict()), 201

@bp.route('/sessions/<int:session_id>', methods=['PUT'])
@jwt_required()
def update_session(session_id):
    user_id = get_jwt_identity()
    session = ChatSession.query.filter_by(id=session_id, user_id=user_id).first_or_404()
    
    data = request.get_json()
    title = data.get('title')
    
    if title:
        session.title = title
        db.session.commit()
        return jsonify(session.to_dict())
    
    return jsonify({"msg": "Title is required"}), 400

@bp.route('/sessions/<int:session_id>', methods=['DELETE'])
@jwt_required()
def delete_session(session_id):
    user_id = get_jwt_identity()
    session = ChatSession.query.filter_by(id=session_id, user_id=user_id).first_or_404()
    db.session.delete(session)
    db.session.commit()
    return jsonify({"msg": "Session deleted"})

@bp.route('/sessions/<int:session_id>/messages', methods=['GET'])
@jwt_required()
def get_messages(session_id):
    user_id = get_jwt_identity()
    session = ChatSession.query.filter_by(id=session_id, user_id=user_id).first_or_404()
    messages = ChatMessage.query.filter_by(session_id=session.id).order_by(ChatMessage.created_at.asc()).all()
    return jsonify([m.to_dict() for m in messages])

@bp.route('/sessions/<int:session_id>/messages', methods=['POST'])
@jwt_required()
def send_message(session_id):
    user_id = get_jwt_identity()
    session = ChatSession.query.filter_by(id=session_id, user_id=user_id).first_or_404()
    
    data = request.get_json()
    question = data.get('question')
    
    if not question:
        return jsonify({"msg": "Question is required"}), 400
        
    # Save User Message
    user_msg = ChatMessage(session_id=session.id, role='user', content=question)
    db.session.add(user_msg)
    
    # Generate Title if first message
    if session.messages == []: # Check before commit or use count
         # Simple title generation: first 20 chars
         session.title = question[:20] + "..." if len(question) > 20 else question
    
    db.session.commit()
    
    # Get Answer
    try:
        result = LLMService.get_answer(question)
        if isinstance(result, dict):
            answer = result.get('answer', 'No answer')
            context = result.get('context', [])
        else:
            answer = str(result)
            context = []
    except Exception as e:
        answer = f"Error: {str(e)}"
        context = []

    # Save Assistant Message
    # We could store context in the message content or a separate field if needed. 
    # For now, just appending it to content if we want it persisted, 
    # OR better: frontend can receive it separately but here we return it in API response.
    # To keep history simple, we store just the answer text.
    bot_msg = ChatMessage(session_id=session.id, role='assistant', content=answer)
    db.session.add(bot_msg)
    
    # Update session timestamp
    session.updated_at = db.func.now()
    
    db.session.commit()
    
    # Return answer AND context so frontend can show "Reasoning" or "Source"
    return jsonify({
        "answer": answer, 
        "context": context,
        "user_msg": user_msg.to_dict(), 
        "bot_msg": bot_msg.to_dict()
    })

