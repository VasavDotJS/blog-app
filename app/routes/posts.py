from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models.post import Post
import bleach, re
from datetime import datetime

posts_bp = Blueprint('posts', __name__)


def make_slug(title):
    s = re.sub(r'[^\w\s-]', '', title.lower())
    s = re.sub(r'[\s_-]+', '-', s).strip('-')
    base = s[:100]
    slug = base
    counter = 1
    while Post.query.filter_by(slug=slug).first():
        slug = f'{base}-{counter}'
        counter += 1
    return slug


def sanitize(val, max_len=500):
    return bleach.clean(str(val).strip())[:max_len]


@posts_bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', '')
    q = Post.query.filter_by(is_published=True)
    if category:
        q = q.filter_by(category=category)
    posts = q.order_by(Post.created_at.desc()).paginate(page=page, per_page=6)
    categories = db.session.query(Post.category).filter_by(is_published=True).distinct().all()
    return render_template('posts/index.html', posts=posts, categories=categories, selected=category)


@posts_bp.route('/post/<slug>')
def detail(slug):
    post = Post.query.filter_by(slug=slug, is_published=True).first_or_404()
    post.views += 1
    db.session.commit()
    return render_template('posts/detail.html', post=post)


@posts_bp.route('/post/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        title = sanitize(request.form.get('title', ''), 200)
        content = request.form.get('content', '')
        excerpt = sanitize(request.form.get('excerpt', ''), 400)
        category = sanitize(request.form.get('category', 'General'), 80)
        is_published = request.form.get('is_published') == 'on'

        if not title or not content:
            flash('Title and content are required.', 'danger')
            return redirect(url_for('posts.create'))

        post = Post(
            title=title,
            slug=make_slug(title),
            content=content,
            excerpt=excerpt or title[:200],
            category=category,
            is_published=is_published,
            user_id=current_user.id,
        )
        post.sanitize_content()
        db.session.add(post)
        db.session.commit()
        flash('Post created!', 'success')
        return redirect(url_for('posts.detail', slug=post.slug))

    return render_template('posts/form.html', post=None, action='Create')


@posts_bp.route('/post/<int:post_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id and not current_user.is_admin():
        abort(403)

    if request.method == 'POST':
        post.title = sanitize(request.form.get('title', ''), 200)
        post.content = request.form.get('content', '')
        post.excerpt = sanitize(request.form.get('excerpt', ''), 400)
        post.category = sanitize(request.form.get('category', 'General'), 80)
        post.is_published = request.form.get('is_published') == 'on'
        post.updated_at = datetime.utcnow()
        post.sanitize_content()
        db.session.commit()
        flash('Post updated!', 'success')
        return redirect(url_for('posts.detail', slug=post.slug))

    return render_template('posts/form.html', post=post, action='Edit')


@posts_bp.route('/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id and not current_user.is_admin():
        abort(403)
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted.', 'info')
    return redirect(url_for('posts.index'))


@posts_bp.route('/my-posts')
@login_required
def my_posts():
    posts = Post.query.filter_by(user_id=current_user.id).order_by(Post.created_at.desc()).all()
    return render_template('posts/my_posts.html', posts=posts)
