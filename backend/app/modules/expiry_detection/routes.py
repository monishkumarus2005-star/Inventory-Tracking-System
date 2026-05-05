"""
Expiry Detection Module - Routes Blueprint
Handles expiry detection and shelf life calculations
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.database import Product, Alert
from app import db
from datetime import datetime, date, timedelta
import calendar

expiry_bp = Blueprint('expiry', __name__)

class ExpiryDetector:
    """Expiry detection and shelf life calculation utilities"""
    
    @staticmethod
    def calculate_shelf_life(product):
        """Calculate remaining shelf life for a product"""
        if not product.expiry_date:
            return {
                'days_remaining': None,
                'status': 'No Expiry Date',
                'percentage_remaining': None,
                'is_expired': False,
                'is_near_expiry': False
            }
        
        today = date.today()
        expiry_date = product.expiry_date
        
        # Calculate days remaining
        days_remaining = (expiry_date - today).days
        
        # Determine status
        if days_remaining < 0:
            status = 'Expired'
            is_expired = True
            is_near_expiry = False
            percentage_remaining = 0
        elif days_remaining <= 15:
            status = 'Near Expiry'
            is_expired = False
            is_near_expiry = True
            percentage_remaining = max(0, min(100, (days_remaining / 15) * 100))
        else:
            status = 'Normal'
            is_expired = False
            is_near_expiry = False            # Calculate percentage based on 30-day window for normal products
            percentage_remaining = min(100, (days_remaining / 30) * 100) if days_remaining <= 30 else 100
        
        return {
            'days_remaining': days_remaining,
            'status': status,
            'percentage_remaining': percentage_remaining,
            'is_expired': is_expired,
            'is_near_expiry': is_near_expiry
        }
    
    @staticmethod
    def get_expiry_summary():
        """Get summary of expiry status for all products"""
        products = Product.query.filter(Product.expiry_date.isnot(None)).all()
        
        summary = {
            'total_products': len(products),
            'expired': 0,
            'near_expiry': 0,
            'normal': 0,
            'no_expiry_date': 0
        }
        
        expiry_details = []
        
        for product in products:
            shelf_life = ExpiryDetector.calculate_shelf_life(product)
            
            if shelf_life['is_expired']:
                summary['expired'] += 1
            elif shelf_life['is_near_expiry']:
                summary['near_expiry'] += 1
            else:
                summary['normal'] += 1
            
            expiry_details.append({
                'product': product,
                'shelf_life': shelf_life
            })
        
        # Count products without expiry dates
        no_expiry_products = Product.query.filter(Product.expiry_date.is_(None)).count()
        summary['no_expiry_date'] = no_expiry_products
        summary['total_with_expiry'] = summary['total_products']
        summary['total_all'] = summary['total_products'] + no_expiry_products
        
        return summary, expiry_details
    
    @staticmethod
    def get_products_expiring_soon(days=30):
        """Get products that will expire within specified days"""
        end_date = date.today() + timedelta(days=days)
        
        products = Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date <= end_date,
            Product.expiry_date >= date.today()
        ).order_by(Product.expiry_date.asc()).all()
        
        return products
    
    @staticmethod
    def get_expired_products():
        """Get all expired products"""
        today = date.today()
        
        products = Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date < today
        ).order_by(Product.expiry_date.asc()).all()
        
        return products
    
    @staticmethod
    def get_expiry_calendar(year=None, month=None):
        """Get calendar view of expiries for a specific month"""
        if not year:
            year = date.today().year
        if not month:
            month = date.today().month
        
        # Get first and last day of month
        first_day = date(year, month, 1)
        if month == 12:
            last_day = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = date(year, month + 1, 1) - timedelta(days=1)
        
        # Get products expiring in this month
        products = Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date >= first_day,
            Product.expiry_date <= last_day
        ).order_by(Product.expiry_date.asc()).all()
        
        # Group by day
        calendar_data = {}
        for product in products:
            expiry_day = product.expiry_date.day
            if expiry_day not in calendar_data:
                calendar_data[expiry_day] = []
            calendar_data[expiry_day].append(product)
        
        # Create calendar matrix
        cal = calendar.monthcalendar(year, month)
        calendar_matrix = []
        
        for week in cal:
            week_data = []
            for day in week:
                if day == 0:
                    week_data.append({'day': None, 'products': []})
                else:
                    week_data.append({
                        'day': day,
                        'products': calendar_data.get(day, [])
                    })
            calendar_matrix.append(week_data)
        
        return {
            'year': year,
            'month': month,
            'month_name': calendar.month_name[month],
            'calendar_matrix': calendar_matrix,
            'total_expiring': len(products)
        }

# Initialize expiry detector
expiry_detector = ExpiryDetector()

@expiry_bp.route('/expiry/dashboard')
@login_required
def expiry_dashboard():
    """Display expiry detection dashboard"""
    summary, expiry_details = expiry_detector.get_expiry_summary()
    
    # Get recent expiries (next 30 days)
    recent_expiries = expiry_detector.get_products_expiring_soon(30)
    
    # Get expired products
    expired_products = expiry_detector.get_expired_products()
    
    return render_template('expiry/dashboard.html',
                         summary=summary,
                         expiry_details=expiry_details,
                         recent_expiries=recent_expiries,
                         expired_products=expired_products)

@expiry_bp.route('/expiry/expiring-soon')
@login_required
def expiring_soon():
    """Display products expiring soon"""
    days = request.args.get('days', 30, type=int)
    products = expiry_detector.get_products_expiring_soon(days)
    
    return render_template('expiry/expiring_soon.html',
                         products=products,
                         days=days)

@expiry_bp.route('/expiry/expired')
@login_required
def expired_products():
    """Display expired products"""
    products = expiry_detector.get_expired_products()
    
    return render_template('expiry/expired.html',
                         products=products)

@expiry_bp.route('/expiry/calendar')
@login_required
def expiry_calendar():
    """Display expiry calendar"""
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    
    calendar_data = expiry_detector.get_expiry_calendar(year, month)
    
    return render_template('expiry/calendar.html',
                         calendar_data=calendar_data)

@expiry_bp.route('/expiry/product/<int:product_id>')
@login_required
def product_expiry_details(product_id):
    """Display detailed expiry information for a product"""
    product = Product.query.get_or_404(product_id)
    shelf_life = expiry_detector.calculate_shelf_life(product)
    
    # Get related alerts
    alerts = Alert.query.filter_by(
        product_id=product_id,
        alert_type=['Near Expiry', 'Expired']
    ).order_by(Alert.created_at.desc()).limit(10).all()
    
    return render_template('expiry/product_expiry.html',
                         product=product,
                         shelf_life=shelf_life,
                         alerts=alerts)

@expiry_bp.route('/expiry/batch-update', methods=['GET', 'POST'])
@login_required
def batch_update_expiry():
    """Batch update expiry dates for multiple products"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('expiry.expiry_dashboard'))
    
    if request.method == 'GET':
        # Get products without expiry dates
        products = Product.query.filter(
            Product.expiry_date.is_(None)
        ).order_by(Product.name).all()
        
        return render_template('expiry/batch_update.html', products=products)
    
    if request.method == 'POST':
        # Process batch update
        product_ids = request.form.getlist('product_ids')
        expiry_dates = request.form.getlist('expiry_dates')
        
        updated_count = 0
        errors = []
        
        for i, product_id in enumerate(product_ids):
            if i < len(expiry_dates) and expiry_dates[i]:
                try:
                    product = Product.query.get(product_id)
                    if product:
                        expiry_date = datetime.strptime(expiry_dates[i], '%Y-%m-%d').date()
                        product.expiry_date = expiry_date
                        
                        # Update product status
                        product.update_status()
                        updated_count += 1
                except ValueError:
                    errors.append(f'Invalid date format for product ID {product_id}')
        
        try:
            db.session.commit()
            
            if updated_count > 0:
                flash(f'Successfully updated expiry dates for {updated_count} products.', 'success')
            
            if errors:
                for error in errors:
                    flash(error, 'error')
                    
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating expiry dates: {str(e)}', 'error')
        
        return redirect(url_for('expiry.expiry_dashboard'))

@expiry_bp.route('/expiry/reports')
@login_required
def expiry_reports():
    """Display expiry reports and analytics"""
    # Get expiry statistics by category
    category_stats = db.session.query(
        Product.category_id,
        db.func.count(Product.product_id).label('total'),
        db.func.sum(db.case([(Product.expiry_date < date.today(), 1)], else_=0)).label('expired'),
        db.func.sum(db.case([(Product.expiry_date >= date.today()) & 
                           (Product.expiry_date <= date.today() + timedelta(days=15)), 1], else_=0)).label('near_expiry')
    ).filter(Product.expiry_date.isnot(None))\
     .group_by(Product.category_id)\
     .all()
    
    # Get monthly expiry trend
    monthly_trend = []
    for i in range(6):
        month_start = date.today().replace(day=1) - timedelta(days=30*i)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        count = Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date >= month_start,
            Product.expiry_date <= month_end
        ).count()
        
        monthly_trend.append({
            'month': month_start.strftime('%Y-%m'),
            'count': count
        })
    
    monthly_trend.reverse()
    
    return render_template('expiry/reports.html',
                         category_stats=category_stats,
                         monthly_trend=monthly_trend)

@expiry_bp.route('/api/expiry/summary')
@login_required
def api_expiry_summary():
    """API endpoint to get expiry summary"""
    summary, _ = expiry_detector.get_expiry_summary()
    
    return jsonify({
        'success': True,
        'summary': summary
    })

@expiry_bp.route('/api/expiry/product/<int:product_id>')
@login_required
def api_product_expiry(product_id):
    """API endpoint to get product expiry information"""
    product = Product.query.get_or_404(product_id)
    shelf_life = expiry_detector.calculate_shelf_life(product)
    
    return jsonify({
        'success': True,
        'product': product.to_dict(),
        'shelf_life': shelf_life
    })

@expiry_bp.route('/api/expiry/calendar')
@login_required
def api_expiry_calendar():
    """API endpoint to get expiry calendar data"""
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    
    calendar_data = expiry_detector.get_expiry_calendar(year, month)
    
    return jsonify({
        'success': True,
        'calendar_data': calendar_data
    })

@expiry_bp.route('/api/expiry/expiring-soon')
@login_required
def api_expiring_soon():
    """API endpoint to get products expiring soon"""
    days = request.args.get('days', 30, type=int)
    products = expiry_detector.get_products_expiring_soon(days)
    
    return jsonify({
        'success': True,
        'products': [product.to_dict() for product in products]
    })

# Helper functions for other modules
def calculate_product_shelf_life(product):
    """Helper function to calculate shelf life for a product"""
    return expiry_detector.calculate_shelf_life(product)

def get_expiry_summary():
    """Helper function to get expiry summary"""
    return expiry_detector.get_expiry_summary()
