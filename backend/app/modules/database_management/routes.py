"""
Database Management Module - Routes Blueprint
Handles database operations, backups, and maintenance
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_required, current_user
from app.models.database import User, Product, Category, Alert, StockMovement, RuleEvaluation, UserSession
from app import db
from datetime import datetime, date
import os
import json
from io import StringIO
import csv

db_bp = Blueprint('database', __name__)

class DatabaseManager:
    """Database management utilities"""
    
    @staticmethod
    def get_database_stats():
        """Get comprehensive database statistics"""
        stats = {
            'users': {
                'total': User.query.count(),
                'active': User.query.filter_by(is_active=True).count(),
                'admin': User.query.filter_by(role='Admin').count(),
                'staff': User.query.filter_by(role='Staff').count()
            },
            'products': {
                'total': Product.query.count(),
                'normal': Product.query.filter_by(status='Normal').count(),
                'near_expiry': Product.query.filter_by(status='Near Expiry').count(),
                'expired': Product.query.filter_by(status='Expired').count(),
                'low_stock': Product.query.filter_by(status='Low Stock').count(),
                'overstock': Product.query.filter_by(status='Overstock').count()
            },
            'categories': {
                'total': Category.query.count()
            },
            'alerts': {
                'total': Alert.query.count(),
                'unread': Alert.query.filter_by(is_read=False).count(),
                'unresolved': Alert.query.filter_by(is_resolved=False).count(),
                'critical': Alert.query.filter_by(severity='Critical').count(),
                'high': Alert.query.filter_by(severity='High').count(),
                'medium': Alert.query.filter_by(severity='Medium').count(),
                'low': Alert.query.filter_by(severity='Low').count()
            },
            'stock_movements': {
                'total': StockMovement.query.count(),
                'in': StockMovement.query.filter_by(movement_type='IN').count(),
                'out': StockMovement.query.filter_by(movement_type='OUT').count()
            },
            'rule_evaluations': {
                'total': RuleEvaluation.query.count(),
                'conditions_met': RuleEvaluation.query.filter_by(condition_met=True).count()
            },
            'user_sessions': {
                'total': UserSession.query.count(),
                'active': UserSession.query.filter_by(is_active=True).count()
            }
        }
        
        # Calculate total inventory value
        total_value = db.session.query(
            db.func.sum(Product.quantity * Product.unit_price)
        ).scalar() or 0
        
        stats['inventory'] = {
            'total_value': float(total_value),
            'total_quantity': db.session.query(db.func.sum(Product.quantity)).scalar() or 0
        }
        
        return stats
    
    @staticmethod
    def export_table_to_csv(table_model, filename_prefix):
        """Export database table to CSV format"""
        output = StringIO()
        writer = csv.writer(output)
        
        # Get column names
        columns = [column.name for column in table_model.__table__.columns]
        writer.writerow(columns)
        
        # Get data
        records = table_model.query.all()
        for record in records:
            row = []
            for column in columns:
                value = getattr(record, column)
                if isinstance(value, (datetime, date)):
                    value = value.isoformat()
                elif value is None:
                    value = ''
                row.append(value)
            writer.writerow(row)
        
        output.seek(0)
        return output.getvalue()
    
    @staticmethod
    def export_table_to_json(table_model):
        """Export database table to JSON format"""
        records = table_model.query.all()
        return [record.to_dict() for record in records]
    
    @staticmethod
    def cleanup_old_data(days=90):
        """Clean up old data"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Clean up old resolved alerts
        old_alerts = Alert.query.filter(
            Alert.is_resolved == True,
            Alert.resolved_at < cutoff_date
        ).all()
        
        # Clean up old user sessions
        old_sessions = UserSession.query.filter(
            UserSession.expires_at < datetime.utcnow()
        ).all()
        
        # Clean up old rule evaluations
        old_evaluations = RuleEvaluation.query.filter(
            RuleEvaluation.evaluated_at < cutoff_date
        ).limit(1000).all()  # Limit to prevent excessive deletion
        
        deleted_count = 0
        
        for alert in old_alerts:
            db.session.delete(alert)
            deleted_count += 1
        
        for session in old_sessions:
            db.session.delete(session)
            deleted_count += 1
        
        for evaluation in old_evaluations:
            db.session.delete(evaluation)
            deleted_count += 1
        
        db.session.commit()
        return deleted_count
    
    @staticmethod
    def get_database_health():
        """Get database health information"""
        health = {
            'total_records': 0,
            'table_sizes': {},
            'issues': []
        }
        
        # Get table sizes
        tables = [
            ('users', User),
            ('products', Product),
            ('categories', Category),
            ('alerts', Alert),
            ('stock_movements', StockMovement),
            ('rule_evaluations', RuleEvaluation),
            ('user_sessions', UserSession)
        ]
        
        for table_name, model in tables:
            count = model.query.count()
            health['table_sizes'][table_name] = count
            health['total_records'] += count
        
        # Check for potential issues
        # Check for expired products still marked as normal
        expired_normal = Product.query.filter(
            Product.expiry_date < date.today(),
            Product.status == 'Normal'
        ).count()
        
        if expired_normal > 0:
            health['issues'].append(f'{expired_normal} expired products still marked as Normal')
        
        # Check for users with no recent activity
        recent_cutoff = datetime.utcnow() - timedelta(days=30)
        inactive_users = User.query.filter(
            User.last_login < recent_cutoff
        ).count()
        
        if inactive_users > 0:
            health['issues'].append(f'{inactive_users} users inactive for over 30 days')
        
        # Check for unresolved critical alerts
        critical_unresolved = Alert.query.filter_by(
            severity='Critical',
            is_resolved=False
        ).count()
        
        if critical_unresolved > 0:
            health['issues'].append(f'{critical_unresolved} unresolved critical alerts')
        
        return health

# Initialize database manager
db_manager = DatabaseManager()

@db_bp.route('/database')
@login_required
def database_dashboard():
    """Display database management dashboard"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    stats = db_manager.get_database_stats()
    health = db_manager.get_database_health()
    
    return render_template('database/dashboard.html',
                         stats=stats,
                         health=health)

@db_bp.route('/database/tables')
@login_required
def database_tables():
    """Display database tables and their contents"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    table_name = request.args.get('table', 'products')
    page = request.args.get('page', 1, type=int)
    
    # Map table names to models
    table_models = {
        'users': User,
        'products': Product,
        'categories': Category,
        'alerts': Alert,
        'stock_movements': StockMovement,
        'rule_evaluations': RuleEvaluation,
        'user_sessions': UserSession
    }
    
    if table_name not in table_models:
        flash('Invalid table name', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    model = table_models[table_name]
    
    # Paginate results
    records = model.query.paginate(
        page=page, per_page=50, error_out=False
    )
    
    return render_template('database/tables.html',
                         table_name=table_name,
                         records=records,
                         columns=[col.name for col in model.__table__.columns])

@db_bp.route('/database/export')
@login_required
def export_data():
    """Export database data"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    table_name = request.args.get('table', 'products')
    format_type = request.args.get('format', 'csv')
    
    # Map table names to models
    table_models = {
        'users': User,
        'products': Product,
        'categories': Category,
        'alerts': Alert,
        'stock_movements': StockMovement,
        'rule_evaluations': RuleEvaluation,
        'user_sessions': UserSession
    }
    
    if table_name not in table_models:
        flash('Invalid table name', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    model = table_models[table_name]
    
    if format_type == 'csv':
        data = db_manager.export_table_to_csv(model, table_name)
        filename = f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        # Create file-like object
        output = StringIO()
        output.write(data)
        output.seek(0)
        
        return send_file(
            StringIO(data),
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
    
    elif format_type == 'json':
        data = db_manager.export_table_to_json(model)
        filename = f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        return jsonify({
            'success': True,
            'data': data,
            'filename': filename
        })
    
    else:
        flash('Invalid export format', 'error')
        return redirect(url_for('database.database_dashboard'))

@db_bp.route('/database/cleanup', methods=['GET', 'POST'])
@login_required
def cleanup_database():
    """Clean up old database records"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    if request.method == 'GET':
        return render_template('database/cleanup.html')
    
    if request.method == 'POST':
        days = request.form.get('days', 90, type=int)
        
        if days < 1:
            flash('Days must be at least 1', 'error')
            return render_template('database/cleanup.html')
        
        try:
            deleted_count = db_manager.cleanup_old_data(days)
            flash(f'Successfully cleaned up {deleted_count} old records', 'success')
            return redirect(url_for('database.database_dashboard'))
        except Exception as e:
            flash(f'Error during cleanup: {str(e)}', 'error')
            return render_template('database/cleanup.html')

@db_bp.route('/database/backup', methods=['GET', 'POST'])
@login_required
def backup_database():
    """Create database backup"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    if request.method == 'GET':
        return render_template('database/backup.html')
    
    if request.method == 'POST':
        backup_type = request.form.get('backup_type', 'full')
        
        try:
            if backup_type == 'full':
                # Export all tables
                backup_data = {}
                tables = ['users', 'products', 'categories', 'alerts', 'stock_movements']
                
                for table in tables:
                    table_models = {
                        'users': User,
                        'products': Product,
                        'categories': Category,
                        'alerts': Alert,
                        'stock_movements': StockMovement
                    }
                    
                    if table in table_models:
                        backup_data[table] = db_manager.export_table_to_json(table_models[table])
                
                filename = f"full_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                
                return jsonify({
                    'success': True,
                    'data': backup_data,
                    'filename': filename,
                    'message': 'Full backup created successfully'
                })
            
            else:
                flash('Invalid backup type', 'error')
                return render_template('database/backup.html')
                
        except Exception as e:
            flash(f'Error creating backup: {str(e)}', 'error')
            return render_template('database/backup.html')

@db_bp.route('/database/maintenance')
@login_required
def database_maintenance():
    """Display database maintenance tools"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    health = db_manager.get_database_health()
    
    return render_template('database/maintenance.html',
                         health=health)

@db_bp.route('/database/optimize', methods=['POST'])
@login_required
def optimize_database():
    """Optimize database performance"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('database.database_dashboard'))
    
    try:
        # Update product statuses
        products = Product.query.all()
        for product in products:
            product.update_status()
        
        # Clean up expired sessions
        expired_sessions = UserSession.query.filter(
            UserSession.expires_at < datetime.utcnow()
        ).all()
        
        for session in expired_sessions:
            db.session.delete(session)
        
        db.session.commit()
        
        flash('Database optimization completed successfully', 'success')
        return redirect(url_for('database.database_maintenance'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during optimization: {str(e)}', 'error')
        return redirect(url_for('database.database_maintenance'))

@db_bp.route('/database/statistics')
@login_required
def database_statistics():
    """Display detailed database statistics"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    stats = db_manager.get_database_stats()
    
    # Get additional statistics
    recent_activity = {
        'new_products_today': Product.query.filter(
            Product.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count(),
        'alerts_today': Alert.query.filter(
            Alert.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count(),
        'stock_movements_today': StockMovement.query.filter(
            StockMovement.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count()
    }
    
    return render_template('database/statistics.html',
                         stats=stats,
                         recent_activity=recent_activity)

@db_bp.route('/api/database/stats')
@login_required
def api_database_stats():
    """API endpoint to get database statistics"""
    if not current_user.is_admin():
        return jsonify({
            'success': False,
            'message': 'Access denied. Admin privileges required.'
        })
    
    stats = db_manager.get_database_stats()
    health = db_manager.get_database_health()
    
    return jsonify({
        'success': True,
        'stats': stats,
        'health': health
    })

@db_bp.route('/api/database/export/<table_name>')
@login_required
def api_export_table(table_name):
    """API endpoint to export table data"""
    if not current_user.is_admin():
        return jsonify({
            'success': False,
            'message': 'Access denied. Admin privileges required.'
        })
    
    format_type = request.args.get('format', 'json')
    
    # Map table names to models
    table_models = {
        'users': User,
        'products': Product,
        'categories': Category,
        'alerts': Alert,
        'stock_movements': StockMovement,
        'rule_evaluations': RuleEvaluation,
        'user_sessions': UserSession
    }
    
    if table_name not in table_models:
        return jsonify({
            'success': False,
            'message': 'Invalid table name'
        })
    
    model = table_models[table_name]
    
    if format_type == 'json':
        data = db_manager.export_table_to_json(model)
        return jsonify({
            'success': True,
            'data': data
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Unsupported format'
        })

# Helper functions for other modules
def get_database_stats():
    """Helper function to get database statistics"""
    return db_manager.get_database_stats()
