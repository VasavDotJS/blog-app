from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db, limiter
from app.models.user import User
from app.models.post import Post
from flask_wtf.csrf import exempt

api_bp = Blueprint('api', __name__)


@api_bp.route('/token', methods=['POST'])
@limiter.limit("10 per hour")
def get_token():
    """Issue JWT token for API consumers."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password) or not user.is_active:
        return jsonify({'error': 'Invalid credentials'}), 401
    token = create_access_token(identity={'id': user.id, 'role': user.role})
    return jsonify({'access_token': token}), 200


@api_bp.route('/posts', methods=['GET'])
def api_posts():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.filter_by(is_published=True).order_by(
        Post.created_at.desc()).paginate(page=page, per_page=10)
    return jsonify({
        'posts': [p.to_dict() for p in posts.items],
        'total': posts.total,
        'pages': posts.pages,
        'current_page': page,
    })


@api_bp.route('/posts/<slug>', methods=['GET'])
def api_post(slug):
    post = Post.query.filter_by(slug=slug, is_published=True).first_or_404()
    return jsonify(post.to_dict())


@api_bp.route('/health', methods=['GET'])
def health():
    try:
        db.session.execute(db.text('SELECT 1'))
        db_ok = True
    except Exception:
        db_ok = False
    status = 200 if db_ok else 503
    return jsonify({'status': 'ok' if db_ok else 'degraded', 'db': db_ok}), status
