"""
Stock Optimization Module - Routes Blueprint
Handles stock optimization and inventory threshold monitoring
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.database import Product, Alert, StockMovement
from app import db
from datetime import datetime, date, timedelta
import sqlalchemy as sa

stock_bp = Blueprint('stock', __name__)

class StockOptimizer:
    """Stock optimization and inventory management utilities"""
    
    @staticmethod
    def get_stock_summary():
        """Get comprehensive stock summary"""
        products = Product.query.all()
        
        summary = {
            'total_products': len(products),
            'total_value': 0,
            'low_stock_count': 0,
            'overstock_count': 0,
            'optimal_stock_count': 0,
            'out_of_stock_count': 0,
            'categories': {}
        }
        
        stock_details = []
        
        for product in products:
            # Calculate product value
            product_value = float(product.unit_price) * product.quantity
            summary['total_value'] += product_value
            
            # Categorize stock status
            if product.quantity == 0:
                stock_status = 'Out of Stock'
                summary['out_of_stock_count'] += 1
            elif product.is_low_stock():
                stock_status = 'Low Stock'
                summary['low_stock_count'] += 1
            elif product.is_overstock():
                stock_status = 'Overstock'
                summary['overstock_count'] += 1
            else:
                stock_status = 'Optimal'
                summary['optimal_stock_count'] += 1
            
            # Track by category
            category_name = product.category.category_name if product.category else 'Unknown'
            if category_name not in summary['categories']:
                summary['categories'][category_name] = {
                    'count': 0,
                    'value': 0,
                    'low_stock': 0,
                    'overstock': 0
                }
            
            summary['categories'][category_name]['count'] += 1
            summary['categories'][category_name]['value'] += product_value
            
            if stock_status == 'Low Stock':
                summary['categories'][category_name]['low_stock'] += 1
            elif stock_status == 'Overstock':
                summary['categories'][category_name]['overstock'] += 1
            
            stock_details.append({
                'product': product,
                'stock_status': stock_status,
                'value': product_value,
                'stock_ratio': product.quantity / product.max_stock if product.max_stock > 0 else 0
            })
        
        return summary, stock_details
    
    @staticmethod
    def get_reorder_recommendations():
        """Get products that need to be reordered"""
        products = Product.query.filter(
            Product.quantity < Product.min_stock
        ).order_by(Product.quantity.asc()).all()
        
        recommendations = []
        
        for product in products:
            # Calculate recommended order quantity
            recommended_qty = product.max_stock - product.quantity
            order_value = float(product.unit_price) * recommended_qty
            
            # Calculate urgency based on stock ratio
            stock_ratio = product.quantity / product.min_stock if product.min_stock > 0 else 0
            if stock_ratio == 0:
                urgency = 'Critical'
            elif stock_ratio < 0.5:
                urgency = 'High'
            else:
                urgency = 'Medium'
            
            recommendations.append({
                'product': product,
                'recommended_quantity': recommended_qty,
                'order_value': order_value,
                'urgency': urgency,
                'stock_ratio': stock_ratio
            })
        
        return recommendations
    
    @staticmethod
    def get_overstock_alerts():
        """Get products that are overstocked"""
        products = Product.query.filter(
            Product.quantity > Product.max_stock
        ).order_by((Product.quantity - Product.max_stock).desc()).all()
        
        overstock_items = []
        
        for product in products:
            excess_quantity = product.quantity - product.max_stock
            excess_value = float(product.unit_price) * excess_quantity
            
            overstock_items.append({
                'product': product,
                'excess_quantity': excess_quantity,
                'excess_value': excess_value,
                'overstock_ratio': product.quantity / product.max_stock
            })
        
        return overstock_items
    
    @staticmethod
    def calculate_optimal_stock_levels(product_id, historical_days=30):
        """Calculate optimal stock levels based on historical usage"""
        # Get recent stock movements
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=historical_days)
        
        movements = StockMovement.query.filter(
            StockMovement.product_id == product_id,
            StockMovement.created_at >= start_date,
            StockMovement.created_at <= end_date,
            StockMovement.movement_type == 'OUT'
        ).all()
        
        if not movements:
            return None
        
        # Calculate average daily usage
        total_usage = sum(m.quantity for m in movements)
        avg_daily_usage = total_usage / historical_days
        
        product = Product.query.get(product_id)
        if not product:
            return None
        
        # Calculate optimal levels
        lead_time_days = 7  # Default lead time
        safety_stock_days = 3  # Safety stock buffer
        
        optimal_min = int(avg_daily_usage * (lead_time_days + safety_stock_days))
        optimal_max = int(avg_daily_usage * (lead_time_days * 2 + safety_stock_days))
        
        return {
            'avg_daily_usage': avg_daily_usage,
            'optimal_min_stock': max(1, optimal_min),
            'optimal_max_stock': max(optimal_min + 1, optimal_max),
            'current_min_stock': product.min_stock,
            'current_max_stock': product.max_stock,
            'recommendation': 'Update recommended' if optimal_min != product.min_stock or optimal_max != product.max_stock else 'Current levels are optimal'
        }
    
    @staticmethod
    def get_stock_turnover_analysis(days=90):
        """Analyze stock turnover rates"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get products with sales data
        products_with_sales = db.session.query(
            Product.product_id,
            Product.name,
            Product.quantity,
            Product.unit_price,
            db.func.sum(db.case([(StockMovement.movement_type == 'OUT', StockMovement.quantity)], else_=0)).label('total_sold'),
            db.func.count(db.case([(StockMovement.movement_type == 'OUT', 1)], else_=0)).label('sale_transactions')
        ).join(StockMovement, Product.product_id == StockMovement.product_id)\
         .filter(StockMovement.created_at >= start_date)\
         .filter(StockMovement.movement_type == 'OUT')\
         .group_by(Product.product_id)\
         .all()
        
        turnover_analysis = []
        
        for product_data in products_with_sales:
            product = Product.query.get(product_data.product_id)
            
            if product_data.total_sold > 0:
                # Calculate turnover rate
                avg_inventory = (product.quantity + product_data.total_sold) / 2
                turnover_rate = product_data.total_sold / avg_inventory if avg_inventory > 0 else 0
                
                # Calculate days of supply
                avg_daily_sales = product_data.total_sold / days
                days_of_supply = product.quantity / avg_daily_sales if avg_daily_sales > 0 else float('inf')
                
                turnover_analysis.append({
                    'product': product,
                    'total_sold': product_data.total_sold,
                    'sale_transactions': product_data.sale_transactions,
                    'turnover_rate': turnover_rate,
                    'days_of_supply': days_of_supply,
                    'avg_daily_sales': avg_daily_sales
                })
        
        # Sort by turnover rate (ascending = slow moving)
        turnover_analysis.sort(key=lambda x: x['turnover_rate'])
        
        return turnover_analysis

# Initialize stock optimizer
stock_optimizer = StockOptimizer()

@stock_bp.route('/stock/dashboard')
@login_required
def stock_dashboard():
    """Display stock optimization dashboard"""
    summary, stock_details = stock_optimizer.get_stock_summary()
    
    # Get reorder recommendations
    reorder_recommendations = stock_optimizer.get_reorder_recommendations()
    
    # Get overstock alerts
    overstock_alerts = stock_optimizer.get_overstock_alerts()
    
    return render_template('stock/dashboard.html',
                         summary=summary,
                         stock_details=stock_details,
                         reorder_recommendations=reorder_recommendations,
                         overstock_alerts=overstock_alerts)

@stock_bp.route('/stock/reorder-recommendations')
@login_required
def reorder_recommendations():
    """Display reorder recommendations"""
    recommendations = stock_optimizer.get_reorder_recommendations()
    
    return render_template('stock/reorder_recommendations.html',
                         recommendations=recommendations)

@stock_bp.route('/stock/overstock-alerts')
@login_required
def overstock_alerts():
    """Display overstock alerts"""
    overstock_items = stock_optimizer.get_overstock_alerts()
    
    return render_template('stock/overstock_alerts.html',
                         overstock_items=overstock_items)

@stock_bp.route('/stock/turnover-analysis')
@login_required
def turnover_analysis():
    """Display stock turnover analysis"""
    days = request.args.get('days', 90, type=int)
    analysis = stock_optimizer.get_stock_turnover_analysis(days)
    
    return render_template('stock/turnover_analysis.html',
                         analysis=analysis,
                         days=days)

@stock_bp.route('/stock/optimize/<int:product_id>')
@login_required
def optimize_product_stock(product_id):
    """Display stock optimization for a specific product"""
    product = Product.query.get_or_404(product_id)
    
    # Get optimal stock recommendations
    recommendations = stock_optimizer.calculate_optimal_stock_levels(product_id)
    
    # Get recent stock movements
    recent_movements = StockMovement.query.filter_by(product_id=product_id)\
                                        .order_by(StockMovement.created_at.desc())\
                                        .limit(20).all()
    
    return render_template('stock/optimize_product.html',
                         product=product,
                         recommendations=recommendations,
                         recent_movements=recent_movements)

@stock_bp.route('/stock/update-levels/<int:product_id>', methods=['POST'])
@login_required
def update_stock_levels(product_id):
    """Update optimal stock levels for a product"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('stock.optimize_product_stock', product_id=product_id))
    
    product = Product.query.get_or_404(product_id)
    
    min_stock = request.form.get('min_stock', type=int)
    max_stock = request.form.get('max_stock', type=int)
    
    # Validation
    if min_stock is None or min_stock < 0:
        flash('Minimum stock must be a non-negative number', 'error')
        return redirect(url_for('stock.optimize_product_stock', product_id=product_id))
    
    if max_stock is None or max_stock < 0:
        flash('Maximum stock must be a non-negative number', 'error')
        return redirect(url_for('stock.optimize_product_stock', product_id=product_id))
    
    if min_stock >= max_stock:
        flash('Minimum stock must be less than maximum stock', 'error')
        return redirect(url_for('stock.optimize_product_stock', product_id=product_id))
    
    # Update product
    product.min_stock = min_stock
    product.max_stock = max_stock
    product.update_status()
    
    db.session.commit()
    
    flash(f'Stock levels updated for "{product.name}"', 'success')
    return redirect(url_for('stock.optimize_product_stock', product_id=product_id))

@stock_bp.route('/stock/batch-update', methods=['GET', 'POST'])
@login_required
def batch_update_stock_levels():
    """Batch update stock levels for multiple products"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('stock.stock_dashboard'))
    
    if request.method == 'GET':
        # Get products that need optimization
        products = Product.query.order_by(Product.name).all()
        
        return render_template('stock/batch_update.html', products=products)
    
    if request.method == 'POST':
        # Process batch update
        product_ids = request.form.getlist('product_ids')
        min_stocks = request.form.getlist('min_stocks')
        max_stocks = request.form.getlist('max_stocks')
        
        updated_count = 0
        errors = []
        
        for i, product_id in enumerate(product_ids):
            if i < len(min_stocks) and i < len(max_stocks):
                try:
                    product = Product.query.get(product_id)
                    if product:
                        min_stock = int(min_stocks[i]) if min_stocks[i] else None
                        max_stock = int(max_stocks[i]) if max_stocks[i] else None
                        
                        if min_stock is not None and max_stock is not None and min_stock < max_stock:
                            product.min_stock = min_stock
                            product.max_stock = max_stock
                            product.update_status()
                            updated_count += 1
                        else:
                            errors.append(f'Invalid stock levels for product ID {product_id}')
                except ValueError:
                    errors.append(f'Invalid number format for product ID {product_id}')
        
        try:
            db.session.commit()
            
            if updated_count > 0:
                flash(f'Successfully updated stock levels for {updated_count} products.', 'success')
            
            if errors:
                for error in errors:
                    flash(error, 'error')
                    
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating stock levels: {str(e)}', 'error')
        
        return redirect(url_for('stock.stock_dashboard'))

@stock_bp.route('/stock/reports')
@login_required
def stock_reports():
    """Display stock reports and analytics"""
    # Get stock summary
    summary, _ = stock_optimizer.get_stock_summary()
    
    # Get turnover analysis
    turnover_analysis = stock_optimizer.get_stock_turnover_analysis()
    
    # Get top 10 slow moving products
    slow_moving = turnover_analysis[:10] if len(turnover_analysis) >= 10 else turnover_analysis
    
    # Get top 10 fast moving products
    fast_moving = turnover_analysis[-10:] if len(turnover_analysis) >= 10 else turnover_analysis
    
    return render_template('stock/reports.html',
                         summary=summary,
                         slow_moving=slow_moving,
                         fast_moving=fast_moving)

@stock_bp.route('/api/stock/summary')
@login_required
def api_stock_summary():
    """API endpoint to get stock summary"""
    summary, _ = stock_optimizer.get_stock_summary()
    
    return jsonify({
        'success': True,
        'summary': summary
    })

@stock_bp.route('/api/stock/recommendations')
@login_required
def api_reorder_recommendations():
    """API endpoint to get reorder recommendations"""
    recommendations = stock_optimizer.get_reorder_recommendations()
    
    return jsonify({
        'success': True,
        'recommendations': [
            {
                'product_id': rec['product'].product_id,
                'product_name': rec['product'].name,
                'current_quantity': rec['product'].quantity,
                'recommended_quantity': rec['recommended_quantity'],
                'order_value': rec['order_value'],
                'urgency': rec['urgency']
            }
            for rec in recommendations
        ]
    })

@stock_bp.route('/api/stock/optimize/<int:product_id>')
@login_required
def api_optimize_product(product_id):
    """API endpoint to get stock optimization for a product"""
    recommendations = stock_optimizer.calculate_optimal_stock_levels(product_id)
    
    return jsonify({
        'success': True,
        'recommendations': recommendations
    })

# Helper functions for other modules
def get_stock_summary():
    """Helper function to get stock summary"""
    return stock_optimizer.get_stock_summary()

def get_reorder_recommendations():
    """Helper function to get reorder recommendations"""
    return stock_optimizer.get_reorder_recommendations()
