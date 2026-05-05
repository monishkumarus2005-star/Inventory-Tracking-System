"""
Rule Engine Module - Routes Blueprint
Implements IF-THEN rule-based logic for inventory management
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.database import Product, Alert, RuleEvaluation
from app import db
from datetime import datetime, date
import logging

rule_bp = Blueprint('rule', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RuleEngine:
    """Rule Engine for evaluating inventory rules"""
    
    def __init__(self):
        self.rules = [
            {
                'name': 'Near Expiry Check',
                'condition': self.check_near_expiry,
                'action': self.create_near_expiry_alert,
                'severity': 'Medium'
            },
            {
                'name': 'Expired Check',
                'condition': self.check_expired,
                'action': self.create_expired_alert,
                'severity': 'High'
            },
            {
                'name': 'Low Stock Check',
                'condition': self.check_low_stock,
                'action': self.create_low_stock_alert,
                'severity': 'Medium'
            },
            {
                'name': 'Overstock Check',
                'condition': self.check_overstock,
                'action': self.create_overstock_alert,
                'severity': 'Low'
            }
        ]
    
    def check_near_expiry(self, product, warning_days=15):
        """Check if product is near expiry"""
        if not product.expiry_date:
            return False
        today = date.today()
        delta = product.expiry_date - today
        return 0 < delta.days <= warning_days
    
    def check_expired(self, product):
        """Check if product is expired"""
        if not product.expiry_date:
            return False
        today = date.today()
        return product.expiry_date < today
    
    def check_low_stock(self, product):
        """Check if product is low stock"""
        return product.quantity < product.min_stock
    
    def check_overstock(self, product):
        """Check if product is overstock"""
        return product.quantity > product.max_stock
    
    def create_near_expiry_alert(self, product):
        """Create near expiry alert"""
        days_to_expiry = product.get_days_to_expiry()
        message = f'Product "{product.name}" will expire in {days_to_expiry} days. Expiry date: {product.expiry_date}'
        
        # Check if similar alert already exists and is unresolved
        existing_alert = Alert.query.filter_by(
            product_id=product.product_id,
            alert_type='Near Expiry',
            is_resolved=False
        ).first()
        
        if existing_alert:
            existing_alert.message = message
            existing_alert.created_at = datetime.utcnow()
            return existing_alert
        
        alert = Alert(
            product_id=product.product_id,
            alert_type='Near Expiry',
            message=message,
            severity='Medium'
        )
        return alert
    
    def create_expired_alert(self, product):
        """Create expired alert"""
        message = f'Product "{product.name}" has expired. Expiry date: {product.expiry_date}'
        
        # Check if similar alert already exists and is unresolved
        existing_alert = Alert.query.filter_by(
            product_id=product.product_id,
            alert_type='Expired',
            is_resolved=False
        ).first()
        
        if existing_alert:
            existing_alert.message = message
            existing_alert.created_at = datetime.utcnow()
            existing_alert.severity = 'Critical'
            return existing_alert
        
        alert = Alert(
            product_id=product.product_id,
            alert_type='Expired',
            message=message,
            severity='Critical'
        )
        return alert
    
    def create_low_stock_alert(self, product):
        """Create low stock alert"""
        message = f'Product "{product.name}" is below minimum stock level. Current: {product.quantity}, Minimum: {product.min_stock}'
        
        # Check if similar alert already exists and is unresolved
        existing_alert = Alert.query.filter_by(
            product_id=product.product_id,
            alert_type='Low Stock',
            is_resolved=False
        ).first()
        
        if existing_alert:
            existing_alert.message = message
            existing_alert.created_at = datetime.utcnow()
            return existing_alert
        
        alert = Alert(
            product_id=product.product_id,
            alert_type='Low Stock',
            message=message,
            severity='Medium'
        )
        return alert
    
    def create_overstock_alert(self, product):
        """Create overstock alert"""
        message = f'Product "{product.name}" exceeds maximum stock level. Current: {product.quantity}, Maximum: {product.max_stock}'
        
        # Check if similar alert already exists and is unresolved
        existing_alert = Alert.query.filter_by(
            product_id=product.product_id,
            alert_type='Overstock',
            is_resolved=False
        ).first()
        
        if existing_alert:
            existing_alert.message = message
            existing_alert.created_at = datetime.utcnow()
            return existing_alert
        
        alert = Alert(
            product_id=product.product_id,
            alert_type='Overstock',
            message=message,
            severity='Low'
        )
        return alert
    
    def evaluate_rules_for_product(self, product, warning_days=15):
        """Evaluate all rules for a single product"""
        results = []
        
        for rule in self.rules:
            try:
                condition_met = rule['condition'](product, warning_days)
                
                # Create rule evaluation record
                evaluation = RuleEvaluation(
                    rule_name=rule['name'],
                    product_id=product.product_id,
                    condition_met=condition_met,
                    action_taken=f'Condition {"met" if condition_met else "not met"}',
                    evaluated_at=datetime.utcnow()
                )
                db.session.add(evaluation)
                
                if condition_met:
                    alert = rule['action'](product)
                    if alert:
                        db.session.add(alert)
                        results.append({
                            'rule': rule['name'],
                            'alert_type': alert.alert_type,
                            'severity': alert.severity,
                            'message': alert.message
                        })
                
            except Exception as e:
                logger.error(f"Error evaluating rule {rule['name']} for product {product.product_id}: {str(e)}")
                continue
        
        return results
    
    def evaluate_all_rules(self, warning_days=15):
        """Evaluate all rules for all products"""
        products = Product.query.all()
        total_results = []
        
        for product in products:
            results = self.evaluate_rules_for_product(product, warning_days)
            if results:
                total_results.extend(results)
        
        try:
            db.session.commit()
            logger.info(f"Rule evaluation completed. Processed {len(products)} products, generated {len(total_results)} alerts")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error committing rule evaluation results: {str(e)}")
        
        return total_results

# Initialize rule engine
rule_engine = RuleEngine()

@rule_bp.route('/rules')
@login_required
def rules_dashboard():
    """Display rules dashboard"""
    # Get recent rule evaluations
    recent_evaluations = RuleEvaluation.query.order_by(
        RuleEvaluation.evaluated_at.desc()
    ).limit(50).all()
    
    # Get rule statistics
    total_evaluations = RuleEvaluation.query.count()
    conditions_met = RuleEvaluation.query.filter_by(condition_met=True).count()
    
    stats = {
        'total_evaluations': total_evaluations,
        'conditions_met': conditions_met,
        'conditions_not_met': total_evaluations - conditions_met,
        'success_rate': (conditions_met / total_evaluations * 100) if total_evaluations > 0 else 0
    }
    
    return render_template('rules/dashboard.html', 
                         evaluations=recent_evaluations,
                         stats=stats)

@rule_bp.route('/rules/evaluate')
@login_required
def evaluate_rules():
    """Manually trigger rule evaluation"""
    warning_days = request.args.get('warning_days', 15, type=int)
    
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('rule.rules_dashboard'))
    
    try:
        results = rule_engine.evaluate_all_rules(warning_days)
        
        # Update product statuses
        products = Product.query.all()
        for product in products:
            product.update_status()
        
        db.session.commit()
        
        flash(f'Rule evaluation completed. Generated {len(results)} alerts.', 'success')
        return redirect(url_for('rule.rules_dashboard'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during rule evaluation: {str(e)}', 'error')
        return redirect(url_for('rule.rules_dashboard'))

@rule_bp.route('/rules/evaluate-product/<int:product_id>')
@login_required
def evaluate_product_rules(product_id):
    """Evaluate rules for a specific product"""
    product = Product.query.get_or_404(product_id)
    warning_days = request.args.get('warning_days', 15, type=int)
    
    try:
        results = rule_engine.evaluate_rules_for_product(product, warning_days)
        
        # Update product status
        product.update_status()
        db.session.commit()
        
        if results:
            flash(f'Rule evaluation for "{product.name}" completed. Generated {len(results)} alerts.', 'success')
        else:
            flash(f'Rule evaluation for "{product.name}" completed. No alerts generated.', 'info')
        
        return redirect(url_for('inventory.view_product', product_id=product_id))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during rule evaluation: {str(e)}', 'error')
        return redirect(url_for('inventory.view_product', product_id=product_id))

@rule_bp.route('/rules/history')
@login_required
def rule_history():
    """Display rule evaluation history"""
    page = request.args.get('page', 1, type=int)
    rule_filter = request.args.get('rule', '')
    product_filter = request.args.get('product', '')
    
    # Build query
    query = RuleEvaluation.query
    
    if rule_filter:
        query = query.filter(RuleEvaluation.rule_name.contains(rule_filter))
    
    if product_filter:
        query = query.join(Product).filter(Product.name.contains(product_filter))
    
    # Order by evaluated_at desc
    query = query.order_by(RuleEvaluation.evaluated_at.desc())
    
    # Paginate
    evaluations = query.paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get unique rule names for filter
    rule_names = db.session.query(RuleEvaluation.rule_name).distinct().all()
    rule_names = [name[0] for name in rule_names]
    
    return render_template('rules/history.html', 
                         evaluations=evaluations,
                         rule_names=rule_names,
                         rule_filter=rule_filter,
                         product_filter=product_filter)

@rule_bp.route('/rules/config')
@login_required
def rule_config():
    """Display rule configuration"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('rule.rules_dashboard'))
    
    # Get current configuration
    from config.config import EXPIRY_WARNING_DAYS, RULE_EVALUATION_INTERVAL
    
    config = {
        'expiry_warning_days': EXPIRY_WARNING_DAYS,
        'rule_evaluation_interval': RULE_EVALUATION_INTERVAL
    }
    
    return render_template('rules/config.html', config=config)

@rule_bp.route('/api/rules/evaluate', methods=['POST'])
@login_required
def api_evaluate_rules():
    """API endpoint to trigger rule evaluation"""
    if not current_user.is_admin():
        return jsonify({
            'success': False,
            'message': 'Access denied. Admin privileges required.'
        })
    
    warning_days = request.json.get('warning_days', 15)
    
    try:
        results = rule_engine.evaluate_all_rules(warning_days)
        
        # Update product statuses
        products = Product.query.all()
        for product in products:
            product.update_status()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Rule evaluation completed. Generated {len(results)} alerts.',
            'results': results
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error during rule evaluation: {str(e)}'
        })

@rule_bp.route('/api/rules/product/<int:product_id>', methods=['POST'])
@login_required
def api_evaluate_product_rules(product_id):
    """API endpoint to evaluate rules for a specific product"""
    product = Product.query.get_or_404(product_id)
    warning_days = request.json.get('warning_days', 15)
    
    try:
        results = rule_engine.evaluate_rules_for_product(product, warning_days)
        
        # Update product status
        product.update_status()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Rule evaluation for "{product.name}" completed.',
            'results': results,
            'product_status': product.status
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error during rule evaluation: {str(e)}'
        })

# Helper function to be called from other modules
def evaluate_product_rules(product_id, warning_days=15):
    """Helper function to evaluate rules for a product"""
    product = Product.query.get(product_id)
    if product:
        return rule_engine.evaluate_rules_for_product(product, warning_days)
    return []

def evaluate_all_inventory_rules(warning_days=15):
    """Helper function to evaluate all inventory rules"""
    return rule_engine.evaluate_all_rules(warning_days)
