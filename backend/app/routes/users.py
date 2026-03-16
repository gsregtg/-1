from flask import Blueprint, request, jsonify
from ..models import User, db
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

bp = Blueprint('users', __name__, url_prefix='/api/users')

def admin_required():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return False
    return True

@bp.route('', methods=['GET'])
@jwt_required()
def get_users():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
    
    users = User.query.all()
    return jsonify([u.to_dict() for u in users])

@bp.route('', methods=['POST'])
@jwt_required()
def create_user():
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'user')
    
    if not username or not password:
        return jsonify({"msg": "Username and password required"}), 400
        
    if User.query.filter_by(username=username).first():
        return jsonify({"msg": "Username already exists"}), 400
        
    new_user = User(username=username, role=role)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()
    
    return jsonify(new_user.to_dict()), 201

@bp.route('/<int:user_id>/status', methods=['PUT'])
@jwt_required()
def toggle_status(user_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    user = User.query.get_or_404(user_id)
    
    # Prevent disabling self
    current_user_id = int(get_jwt_identity())
    if user.id == current_user_id:
         return jsonify({"msg": "Cannot disable yourself"}), 400

    data = request.get_json()
    is_active = data.get('is_active')
    
    if is_active is None:
        return jsonify({"msg": "is_active is required"}), 400
        
    user.is_active = bool(is_active)
    db.session.commit()
    
    return jsonify(user.to_dict())

@bp.route('/<int:user_id>/reset-password', methods=['PUT'])
@jwt_required()
def reset_password(user_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    user = User.query.get_or_404(user_id)
    
    data = request.get_json()
    new_password = data.get('password')
    
    if not new_password:
        return jsonify({"msg": "New password is required"}), 400
        
    user.set_password(new_password)
    db.session.commit()
    
    return jsonify({"msg": "Password reset successfully"})

@bp.route('/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    if not admin_required():
        return jsonify({"msg": "Admins only"}), 403
        
    user = User.query.get_or_404(user_id)
    
    # Prevent deleting self
    current_user_id = int(get_jwt_identity())
    if user.id == current_user_id:
         return jsonify({"msg": "Cannot delete yourself"}), 400
         
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({"msg": "User deleted successfully"})