from flask import Blueprint, jsonify
from ..models import User, Document, db
from ..services.neo4j_service import Neo4jService
from flask_jwt_extended import jwt_required

bp = Blueprint('main', __name__, url_prefix='/api')

@bp.route('/stats', methods=['GET'])
def get_stats():
    # System stats
    user_count = User.query.count()
    doc_count = Document.query.count()
    
    # Neo4j stats
    try:
        graph_stats = Neo4jService.get_stats()
    except Exception as e:
        graph_stats = {"nodes": 0, "relationships": 0, "error": str(e)}
        
    return jsonify({
        "user_count": user_count,
        "document_count": doc_count,
        "kg_nodes": graph_stats.get('nodes', 0),
        "kg_relationships": graph_stats.get('relationships', 0)
    })
