from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models.user import User
from app.models.post import Post
from functools import wraps

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            abort(403)
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_posts = Post.query.count()
    published = Post.query.filter_by(is_published=True).count()
    total_views = db.session.query(db.func.sum(Post.views)).scalar() or 0
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_posts=total_posts,
                           published=published,
                           total_views=total_views,
                           recent_users=recent_users,
                           recent_posts=recent_posts)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You can't deactivate yourself.", 'danger')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        state = 'activated' if user.is_active else 'deactivated'
        flash(f'User {user.username} {state}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@login_required
@admin_required
def change_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role', 'user')
    if new_role in ('user', 'admin') and user.id != current_user.id:
        user.role = new_role
        db.session.commit()
        flash(f'{user.username} is now {new_role}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/posts')
@login_required
@admin_required
def posts():
    all_posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template('admin/posts.html', posts=all_posts)


@admin_bp.route('/posts/<int:post_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_post(post_id):
    post = Post.query.get_or_404(post_id)
    post.is_published = not post.is_published
    db.session.commit()
    state = 'published' if post.is_published else 'unpublished'
    flash(f'Post "{post.title}" {state}.', 'success')
    return redirect(url_for('admin.posts'))


@admin_bp.route('/posts/<int:post_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted.', 'info')
    return redirect(url_for('admin.posts'))
