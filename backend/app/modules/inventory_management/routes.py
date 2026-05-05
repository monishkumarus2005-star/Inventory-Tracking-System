"""
Inventory Management Module - Routes Blueprint
Handles CRUD operations for products and inventory management
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.database import Product, Category, StockMovement
from app import db
from datetime import datetime

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/products')
@login_required
def products_list():
    """Display list of all products"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '', type=int)
    status_filter = request.args.get('status', '')
    
    # Build query
    query = Product.query
    
    if search:
        query = query.filter(Product.name.contains(search))
    
    if category_filter:
        query = query.filter(Product.category_id == category_filter)
    
    if status_filter:
        query = query.filter(Product.status == status_filter)
    
    # Order by created_at desc
    query = query.order_by(Product.created_at.desc())
    
    # Paginate
    products = query.paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get categories for filter
    categories = Category.query.all()
    
    return render_template('inventory/products.html', 
                         products=products, 
                         categories=categories,
                         search=search,
                         category_filter=category_filter,
                         status_filter=status_filter)

@inventory_bp.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    """Add new product"""
    if request.method == 'GET':
        categories = Category.query.all()
        return render_template('inventory/add_product.html', categories=categories)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category_id = request.form.get('category_id', type=int)
        quantity = request.form.get('quantity', type=int)
        unit = request.form.get('unit', 'pieces')
        manufacture_date = request.form.get('manufacture_date')
        expiry_date = request.form.get('expiry_date')
        min_stock = request.form.get('min_stock', type=int)
        max_stock = request.form.get('max_stock', type=int)
        unit_price = request.form.get('unit_price', type=float)
        supplier = request.form.get('supplier', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        errors = []
        
        if not name:
            errors.append('Product name is required')
        
        if not category_id:
            errors.append('Category is required')
        
        if quantity is None or quantity < 0:
            errors.append('Quantity must be a non-negative number')
        
        if min_stock is None or min_stock < 0:
            errors.append('Minimum stock must be a non-negative number')
        
        if max_stock is None or max_stock < 0:
            errors.append('Maximum stock must be a non-negative number')
        
        if min_stock and max_stock and min_stock >= max_stock:
            errors.append('Minimum stock must be less than maximum stock')
        
        if unit_price is None or unit_price < 0:
            errors.append('Unit price must be a non-negative number')
        
        # Date validation
        if manufacture_date:
            try:
                manufacture_date = datetime.strptime(manufacture_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid manufacture date format')
        
        if expiry_date:
            try:
                expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid expiry date format')
        
        if manufacture_date and expiry_date and manufacture_date > expiry_date:
            errors.append('Manufacture date cannot be after expiry date')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            categories = Category.query.all()
            return render_template('inventory/add_product.html', 
                                 categories=categories,
                                 form_data=request.form)
        
        # Create product
        product = Product(
            name=name,
            category_id=category_id,
            quantity=quantity,
            unit=unit,
            manufacture_date=manufacture_date,
            expiry_date=expiry_date,
            min_stock=min_stock,
            max_stock=max_stock,
            unit_price=unit_price,
            supplier=supplier,
            description=description,
            created_by=current_user.user_id
        )
        
        # Update status based on conditions
        product.update_status()
        
        db.session.add(product)
        db.session.commit()
        
        # Create initial stock movement if quantity > 0
        if quantity > 0:
            movement = StockMovement(
                product_id=product.product_id,
                movement_type='IN',
                quantity=quantity,
                reference_number='INITIAL',
                reason='Initial stock',
                created_by=current_user.user_id
            )
            db.session.add(movement)
            db.session.commit()
        
        flash(f'Product "{name}" added successfully', 'success')
        return redirect(url_for('inventory.products_list'))

@inventory_bp.route('/products/<int:product_id>')
@login_required
def view_product(product_id):
    """View product details"""
    product = Product.query.get_or_404(product_id)
    
    # Get recent stock movements
    movements = StockMovement.query.filter_by(product_id=product_id)\
                                 .order_by(StockMovement.created_at.desc())\
                                 .limit(10).all()
    
    return render_template('inventory/view_product.html', 
                         product=product, 
                         movements=movements)

@inventory_bp.route('/products/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    """Edit product"""
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'GET':
        categories = Category.query.all()
        return render_template('inventory/edit_product.html', 
                             product=product, 
                             categories=categories)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category_id = request.form.get('category_id', type=int)
        quantity = request.form.get('quantity', type=int)
        unit = request.form.get('unit', 'pieces')
        manufacture_date = request.form.get('manufacture_date')
        expiry_date = request.form.get('expiry_date')
        min_stock = request.form.get('min_stock', type=int)
        max_stock = request.form.get('max_stock', type=int)
        unit_price = request.form.get('unit_price', type=float)
        supplier = request.form.get('supplier', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        errors = []
        
        if not name:
            errors.append('Product name is required')
        
        if not category_id:
            errors.append('Category is required')
        
        if quantity is None or quantity < 0:
            errors.append('Quantity must be a non-negative number')
        
        if min_stock is None or min_stock < 0:
            errors.append('Minimum stock must be a non-negative number')
        
        if max_stock is None or max_stock < 0:
            errors.append('Maximum stock must be a non-negative number')
        
        if min_stock and max_stock and min_stock >= max_stock:
            errors.append('Minimum stock must be less than maximum stock')
        
        if unit_price is None or unit_price < 0:
            errors.append('Unit price must be a non-negative number')
        
        # Date validation
        if manufacture_date:
            try:
                manufacture_date = datetime.strptime(manufacture_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid manufacture date format')
        
        if expiry_date:
            try:
                expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid expiry date format')
        
        if manufacture_date and expiry_date and manufacture_date > expiry_date:
            errors.append('Manufacture date cannot be after expiry date')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            categories = Category.query.all()
            return render_template('inventory/edit_product.html', 
                                 product=product,
                                 categories=categories,
                                 form_data=request.form)
        
        # Track quantity change for stock movement
        old_quantity = product.quantity
        
        # Update product
        product.name = name
        product.category_id = category_id
        product.quantity = quantity
        product.unit = unit
        product.manufacture_date = manufacture_date
        product.expiry_date = expiry_date
        product.min_stock = min_stock
        product.max_stock = max_stock
        product.unit_price = unit_price
        product.supplier = supplier
        product.description = description
        
        # Update status based on conditions
        product.update_status()
        
        db.session.commit()
        
        # Create stock movement if quantity changed
        if old_quantity != quantity:
            movement_type = 'IN' if quantity > old_quantity else 'OUT'
            movement_quantity = abs(quantity - old_quantity)
            
            movement = StockMovement(
                product_id=product.product_id,
                movement_type=movement_type,
                quantity=movement_quantity,
                reference_number='ADJUSTMENT',
                reason='Inventory adjustment',
                created_by=current_user.user_id
            )
            db.session.add(movement)
            db.session.commit()
        
        flash(f'Product "{name}" updated successfully', 'success')
        return redirect(url_for('inventory.view_product', product_id=product_id))

@inventory_bp.route('/products/<int:product_id>/delete', methods=['POST'])
@login_required
def delete_product(product_id):
    """Delete product"""
    product = Product.query.get_or_404(product_id)
    name = product.name
    
    db.session.delete(product)
    db.session.commit()
    
    flash(f'Product "{name}" deleted successfully', 'success')
    return redirect(url_for('inventory.products_list'))

@inventory_bp.route('/stock-movement', methods=['GET', 'POST'])
@login_required
def stock_movement():
    """Handle stock movements"""
    if request.method == 'GET':
        products = Product.query.order_by(Product.name).all()
        return render_template('inventory/stock_movement.html', products=products)
    
    if request.method == 'POST':
        product_id = request.form.get('product_id', type=int)
        movement_type = request.form.get('movement_type')
        quantity = request.form.get('quantity', type=int)
        reference_number = request.form.get('reference_number', '').strip()
        reason = request.form.get('reason', '').strip()
        
        # Validation
        errors = []
        
        if not product_id:
            errors.append('Product is required')
        
        if movement_type not in ['IN', 'OUT']:
            errors.append('Invalid movement type')
        
        if quantity is None or quantity <= 0:
            errors.append('Quantity must be a positive number')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            products = Product.query.order_by(Product.name).all()
            return render_template('inventory/stock_movement.html', 
                                 products=products,
                                 form_data=request.form)
        
        product = Product.query.get_or_404(product_id)
        
        # Check if sufficient stock for OUT movement
        if movement_type == 'OUT' and product.quantity < quantity:
            flash(f'Insufficient stock. Available: {product.quantity}, Requested: {quantity}', 'error')
            products = Product.query.order_by(Product.name).all()
            return render_template('inventory/stock_movement.html', 
                                 products=products,
                                 form_data=request.form)
        
        # Update product quantity
        if movement_type == 'IN':
            product.quantity += quantity
        else:
            product.quantity -= quantity
        
        # Update product status
        product.update_status()
        
        # Create stock movement record
        movement = StockMovement(
            product_id=product_id,
            movement_type=movement_type,
            quantity=quantity,
            reference_number=reference_number or 'MANUAL',
            reason=reason or 'Manual adjustment',
            created_by=current_user.user_id
        )
        
        db.session.add(movement)
        db.session.commit()
        
        action = 'added to' if movement_type == 'IN' else 'removed from'
        flash(f'{quantity} {product.unit} {action} "{product.name}" successfully', 'success')
        return redirect(url_for('inventory.view_product', product_id=product_id))

@inventory_bp.route('/categories')
@login_required
def categories_list():
    """Display list of categories"""
    categories = Category.query.order_by(Category.category_name).all()
    return render_template('inventory/categories.html', categories=categories)

@inventory_bp.route('/categories/add', methods=['GET', 'POST'])
@login_required
def add_category():
    """Add new category"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('inventory.categories_list'))
    
    if request.method == 'GET':
        return render_template('inventory/add_category.html')
    
    if request.method == 'POST':
        category_name = request.form.get('category_name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not category_name:
            flash('Category name is required', 'error')
            return render_template('inventory/add_category.html', form_data=request.form)
        
        if Category.query.filter_by(category_name=category_name).first():
            flash('Category already exists', 'error')
            return render_template('inventory/add_category.html', form_data=request.form)
        
        category = Category(
            category_name=category_name,
            description=description
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash(f'Category "{category_name}" added successfully', 'success')
        return redirect(url_for('inventory.categories_list'))

@inventory_bp.route('/api/products')
@login_required
def api_products():
    """API endpoint to get products as JSON"""
    search = request.args.get('search', '')
    category_id = request.args.get('category_id', type=int)
    
    query = Product.query
    
    if search:
        query = query.filter(Product.name.contains(search))
    
    if category_id:
        query = query.filter(Product.category_id == category_id)
    
    products = query.limit(50).all()
    
    return jsonify({
        'success': True,
        'products': [product.to_dict() for product in products]
    })

@inventory_bp.route('/api/product/<int:product_id>')
@login_required
def api_product(product_id):
    """API endpoint to get single product as JSON"""
    product = Product.query.get_or_404(product_id)
    return jsonify({
        'success': True,
        'product': product.to_dict()
    })
