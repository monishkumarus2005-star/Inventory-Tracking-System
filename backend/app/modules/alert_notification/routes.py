"""
Alert & Notification Module - Routes Blueprint
Handles real-time alerts and notifications
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.database import Alert, Product, User
from app import db
from datetime import datetime, timedelta
import sqlalchemy as sa

alert_bp = Blueprint('alert', __name__)

class AlertManager:
    """Alert management and notification utilities"""
    
    @staticmethod
    def create_alert(product_id, alert_type, message, severity='Medium'):
        """Create a new alert"""
        # Check if similar unresolved alert already exists
        existing_alert = Alert.query.filter_by(
            product_id=product_id,
            alert_type=alert_type,
            is_resolved=False
        ).first()
        
        if existing_alert:
            # Update existing alert
            existing_alert.message = message
            existing_alert.severity = severity
            existing_alert.created_at = datetime.utcnow()
            return existing_alert
        
        # Create new alert
        alert = Alert(
            product_id=product_id,
            alert_type=alert_type,
            message=message,
            severity=severity
        )
        
        db.session.add(alert)
        return alert
    
    @staticmethod
    def get_alerts_summary():
        """Get comprehensive alerts summary"""
        alerts = Alert.query.all()
        
        summary = {
            'total_alerts': len(alerts),
            'unread_alerts': 0,
            'unresolved_alerts': 0,
            'critical_alerts': 0,
            'high_alerts': 0,
            'medium_alerts': 0,
            'low_alerts': 0,
            'by_type': {
                'Near Expiry': 0,
                'Expired': 0,
                'Low Stock': 0,
                'Overstock': 0
            },
            'recent_alerts': []
        }
        
        for alert in alerts:
            if not alert.is_read:
                summary['unread_alerts'] += 1
            
            if not alert.is_resolved:
                summary['unresolved_alerts'] += 1
            
            # Count by severity
            if alert.severity == 'Critical':
                summary['critical_alerts'] += 1
            elif alert.severity == 'High':
                summary['high_alerts'] += 1
            elif alert.severity == 'Medium':
                summary['medium_alerts'] += 1
            elif alert.severity == 'Low':
                summary['low_alerts'] += 1
            
            # Count by type
            if alert.alert_type in summary['by_type']:
                summary['by_type'][alert.alert_type] += 1
        
        # Get recent alerts (last 24 hours)
        recent_cutoff = datetime.utcnow() - timedelta(hours=24)
        recent_alerts = Alert.query.filter(
            Alert.created_at >= recent_cutoff
        ).order_by(Alert.created_at.desc()).limit(10).all()
        
        summary['recent_alerts'] = recent_alerts
        
        return summary
    
    @staticmethod
    def get_alert_statistics(days=30):
        """Get alert statistics for the specified period"""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get alerts created in the period
        period_alerts = Alert.query.filter(
            Alert.created_at >= start_date
        ).all()
        
        # Group by day
        daily_stats = {}
        for alert in period_alerts:
            day_key = alert.created_at.strftime('%Y-%m-%d')
            if day_key not in daily_stats:
                daily_stats[day_key] = {
                    'total': 0,
                    'critical': 0,
                    'high': 0,
                    'medium': 0,
                    'low': 0
                }
            
            daily_stats[day_key]['total'] += 1
            daily_stats[day_key][alert.severity.lower()] += 1
        
        # Get top alert types
        type_stats = db.session.query(
            Alert.alert_type,
            db.func.count(Alert.alert_id).label('count')
        ).filter(Alert.created_at >= start_date)\
         .group_by(Alert.alert_type)\
         .order_by(db.desc('count'))\
         .all()
        
        # Get top products with alerts
        product_stats = db.session.query(
            Product.product_id,
            Product.name,
            db.func.count(Alert.alert_id).label('alert_count')
        ).join(Alert, Product.product_id == Alert.product_id)\
         .filter(Alert.created_at >= start_date)\
         .group_by(Product.product_id)\
         .order_by(db.desc('alert_count'))\
         .limit(10)\
         .all()
        
        return {
            'daily_stats': daily_stats,
            'type_stats': type_stats,
            'product_stats': product_stats,
            'total_period_alerts': len(period_alerts)
        }
    
    @staticmethod
    def mark_alerts_read(alert_ids=None, user_id=None):
        """Mark alerts as read"""
        query = Alert.query
        
        if alert_ids:
            query = query.filter(Alert.alert_id.in_(alert_ids))
        
        alerts = query.filter_by(is_read=False).all()
        
        for alert in alerts:
            alert.is_read = True
        
        db.session.commit()
        return len(alerts)
    
    @staticmethod
    def resolve_alerts(alert_ids=None, user_id=None):
        """Resolve alerts"""
        query = Alert.query
        
        if alert_ids:
            query = query.filter(Alert.alert_id.in_(alert_ids))
        
        alerts = query.filter_by(is_resolved=False).all()
        
        for alert in alerts:
            alert.is_resolved = True
            alert.resolved_at = datetime.utcnow()
            if user_id:
                alert.resolved_by = user_id
        
        db.session.commit()
        return len(alerts)
    
    @staticmethod
    def cleanup_old_alerts(days=90):
        """Clean up old resolved alerts"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        old_alerts = Alert.query.filter(
            Alert.is_resolved == True,
            Alert.resolved_at < cutoff_date
        ).all()
        
        for alert in old_alerts:
            db.session.delete(alert)
        
        db.session.commit()
        return len(old_alerts)

# Initialize alert manager
alert_manager = AlertManager()

@alert_bp.route('/alerts')
@login_required
def alerts_list():
    """Display list of alerts"""
    page = request.args.get('page', 1, type=int)
    type_filter = request.args.get('type', '')
    severity_filter = request.args.get('severity', '')
    status_filter = request.args.get('status', '')
    
    # Build query
    query = Alert.query
    
    if type_filter:
        query = query.filter(Alert.alert_type == type_filter)
    
    if severity_filter:
        query = query.filter(Alert.severity == severity_filter)
    
    if status_filter == 'unread':
        query = query.filter(Alert.is_read == False)
    elif status_filter == 'unresolved':
        query = query.filter(Alert.is_resolved == False)
    elif status_filter == 'resolved':
        query = query.filter(Alert.is_resolved == True)
    
    # Order by created_at desc
    query = query.order_by(Alert.created_at.desc())
    
    # Paginate
    alerts = query.paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('alerts/list.html',
                         alerts=alerts,
                         type_filter=type_filter,
                         severity_filter=severity_filter,
                         status_filter=status_filter)

@alert_bp.route('/alerts/dashboard')
@login_required
def alerts_dashboard():
    """Display alerts dashboard"""
    summary = alert_manager.get_alerts_summary()
    statistics = alert_manager.get_alert_statistics()
    
    # Get recent unresolved alerts
    recent_unresolved = Alert.query.filter_by(is_resolved=False)\
                                  .order_by(Alert.created_at.desc())\
                                  .limit(10).all()
    
    return render_template('alerts/dashboard.html',
                         summary=summary,
                         statistics=statistics,
                         recent_unresolved=recent_unresolved)

@alert_bp.route('/alerts/<int:alert_id>')
@login_required
def view_alert(alert_id):
    """View alert details"""
    alert = Alert.query.get_or_404(alert_id)
    
    # Mark as read if not already read
    if not alert.is_read:
        alert.is_read = True
        db.session.commit()
    
    return render_template('alerts/view.html', alert=alert)

@alert_bp.route('/alerts/mark-read', methods=['POST'])
@login_required
def mark_alerts_read():
    """Mark selected alerts as read"""
    alert_ids = request.form.getlist('alert_ids')
    
    if not alert_ids:
        flash('No alerts selected', 'warning')
        return redirect(url_for('alert.alerts_list'))
    
    count = alert_manager.mark_alerts_read(alert_ids, current_user.user_id)
    flash(f'{count} alert(s) marked as read', 'success')
    
    return redirect(url_for('alert.alerts_list'))

@alert_bp.route('/alerts/resolve', methods=['POST'])
@login_required
def resolve_alerts():
    """Resolve selected alerts"""
    alert_ids = request.form.getlist('alert_ids')
    
    if not alert_ids:
        flash('No alerts selected', 'warning')
        return redirect(url_for('alert.alerts_list'))
    
    count = alert_manager.resolve_alerts(alert_ids, current_user.user_id)
    flash(f'{count} alert(s) resolved', 'success')
    
    return redirect(url_for('alert.alerts_list'))

@alert_bp.route('/alerts/<int:alert_id>/resolve', methods=['POST'])
@login_required
def resolve_single_alert(alert_id):
    """Resolve a single alert"""
    alert = Alert.query.get_or_404(alert_id)
    
    alert.is_resolved = True
    alert.resolved_at = datetime.utcnow()
    alert.resolved_by = current_user.user_id
    
    db.session.commit()
    
    flash(f'Alert resolved: {alert.message}', 'success')
    return redirect(url_for('alert.view_alert', alert_id=alert_id))

@alert_bp.route('/alerts/create', methods=['GET', 'POST'])
@login_required
def create_alert():
    """Create manual alert"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('alert.alerts_dashboard'))
    
    if request.method == 'GET':
        products = Product.query.order_by(Product.name).all()
        return render_template('alerts/create.html', products=products)
    
    if request.method == 'POST':
        product_id = request.form.get('product_id', type=int)
        alert_type = request.form.get('alert_type')
        message = request.form.get('message', '').strip()
        severity = request.form.get('severity', 'Medium')
        
        # Validation
        if not product_id:
            flash('Product is required', 'error')
            products = Product.query.order_by(Product.name).all()
            return render_template('alerts/create.html', 
                                 products=products,
                                 form_data=request.form)
        
        if not message:
            flash('Message is required', 'error')
            products = Product.query.order_by(Product.name).all()
            return render_template('alerts/create.html', 
                                 products=products,
                                 form_data=request.form)
        
        # Create alert
        alert = alert_manager.create_alert(product_id, alert_type, message, severity)
        
        try:
            db.session.commit()
            flash('Alert created successfully', 'success')
            return redirect(url_for('alert.view_alert', alert_id=alert.alert_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating alert: {str(e)}', 'error')
            products = Product.query.order_by(Product.name).all()
            return render_template('alerts/create.html', 
                                 products=products,
                                 form_data=request.form)

@alert_bp.route('/alerts/cleanup', methods=['POST'])
@login_required
def cleanup_alerts():
    """Clean up old resolved alerts"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('alert.alerts_dashboard'))
    
    days = request.form.get('days', 90, type=int)
    count = alert_manager.cleanup_old_alerts(days)
    
    flash(f'Cleaned up {count} old resolved alerts', 'success')
    return redirect(url_for('alert.alerts_dashboard'))

@alert_bp.route('/alerts/statistics')
@login_required
def alerts_statistics():
    """Display detailed alert statistics"""
    days = request.args.get('days', 30, type=int)
    statistics = alert_manager.get_alert_statistics(days)
    
    return render_template('alerts/statistics.html',
                         statistics=statistics,
                         days=days)

@alert_bp.route('/api/alerts')
@login_required
def api_alerts():
    """API endpoint to get alerts as JSON"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    
    query = Alert.query
    
    if unread_only:
        query = query.filter(Alert.is_read == False)
    
    # Paginate
    alerts = query.order_by(Alert.created_at.desc())\
                  .paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'success': True,
        'alerts': [alert.to_dict() for alert in alerts.items],
        'pagination': {
            'page': alerts.page,
            'pages': alerts.pages,
            'per_page': alerts.per_page,
            'total': alerts.total,
            'has_next': alerts.has_next,
            'has_prev': alerts.has_prev
        }
    })

@alert_bp.route('/api/alerts/unread-count')
@login_required
def api_unread_count():
    """API endpoint to get unread alerts count"""
    count = Alert.query.filter_by(is_read=False).count()
    
    return jsonify({
        'success': True,
        'unread_count': count
    })

@alert_bp.route('/api/alerts/summary')
@login_required
def api_alerts_summary():
    """API endpoint to get alerts summary"""
    summary = alert_manager.get_alerts_summary()
    
    return jsonify({
        'success': True,
        'summary': {
            'total_alerts': summary['total_alerts'],
            'unread_alerts': summary['unread_alerts'],
            'unresolved_alerts': summary['unresolved_alerts'],
            'critical_alerts': summary['critical_alerts'],
            'high_alerts': summary['high_alerts'],
            'medium_alerts': summary['medium_alerts'],
            'low_alerts': summary['low_alerts'],
            'by_type': summary['by_type']
        }
    })

@alert_bp.route('/api/alerts/<int:alert_id>/read', methods=['POST'])
@login_required
def api_mark_alert_read(alert_id):
    """API endpoint to mark single alert as read"""
    alert = Alert.query.get_or_404(alert_id)
    
    if not alert.is_read:
        alert.is_read = True
        db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Alert marked as read'
    })

@alert_bp.route('/api/alerts/<int:alert_id>/resolve', methods=['POST'])
@login_required
def api_resolve_alert(alert_id):
    """API endpoint to resolve single alert"""
    alert = Alert.query.get_or_404(alert_id)
    
    if not alert.is_resolved:
        alert.is_resolved = True
        alert.resolved_at = datetime.utcnow()
        alert.resolved_by = current_user.user_id
        db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Alert resolved'
    })

# Helper functions for other modules
def create_alert(product_id, alert_type, message, severity='Medium'):
    """Helper function to create an alert"""
    return alert_manager.create_alert(product_id, alert_type, message, severity)

def get_alerts_summary():
    """Helper function to get alerts summary"""
    return alert_manager.get_alerts_summary()
