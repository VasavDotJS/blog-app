from app import db
from datetime import datetime
import bleach


ALLOWED_TAGS = ['p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'h2', 'h3', 'blockquote', 'a', 'code', 'pre']
ALLOWED_ATTRS = {'a': ['href', 'title']}


class Post(db.Model):
    __tablename__ = 'posts'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    content = db.Column(db.Text, nullable=False)
    excerpt = db.Column(db.String(400))
    image_url = db.Column(db.String(500))  # S3 URL
    category = db.Column(db.String(80), default='General')
    is_published = db.Column(db.Boolean, default=False)
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def sanitize_content(self):
        """XSS prevention: strip disallowed HTML tags."""
        self.content = bleach.clean(self.content, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'excerpt': self.excerpt,
            'category': self.category,
            'is_published': self.is_published,
            'views': self.views,
            'created_at': self.created_at.isoformat(),
            'author': self.author.username if self.author else None,
        }

    def __repr__(self):
        return f'<Post {self.title}>'
