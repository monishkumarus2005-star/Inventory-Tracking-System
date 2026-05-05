"""
User Management Module - Routes Blueprint
Handles user authentication, registration, and role-based access control
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app.models.database import User, UserSession
from app import db, csrf
from datetime import datetime, timedelta
import secrets

user_bp = Blueprint('user', __name__)

@user_bp.route('/login', methods=['GET', 'POST'])
@csrf.exempt
def login():
    """Handle user login"""
    if request.method == 'GET':
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.dashboard'))
        return render_template('auth/login.html')
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        if not username or not password:
            flash('Please enter both username and password', 'error')
            return render_template('auth/login.html')
        
        # Find user by username or email
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if user and user.check_password(password) and user.is_active:
            # Login user
            login_user(user, remember=remember)
            
            # Update last login
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            # Create session record
            session_id = secrets.token_hex(16)
            user_session = UserSession(
                session_id=session_id,
                user_id=user.user_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                expires_at=datetime.utcnow() + timedelta(hours=24)
            )
            db.session.add(user_session)
            db.session.commit()
            
            # Store session info
            session['user_id'] = user.user_id
            session['session_id'] = session_id
            
            flash(f'Welcome back, {user.get_full_name()}!', 'success')
            
            # Redirect to requested page or dashboard
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard.dashboard'))
        else:
            flash('Invalid username or password', 'error')
            return render_template('auth/login.html')

@user_bp.route('/logout')
@login_required
def logout():
    """Handle user logout"""
    # Mark session as inactive
    session_id = session.get('session_id')
    if session_id:
        user_session = UserSession.query.filter_by(session_id=session_id).first()
        if user_session:
            user_session.is_active = False
            db.session.commit()
    
    # Clear Flask session
    session.clear()
    
    # Logout user
    logout_user()
    
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('user.login'))

@user_bp.route('/profile')
@login_required
def profile():
    """Display user profile"""
    return render_template('auth/profile.html', user=current_user)

@user_bp.route('/users')
@login_required
def users_list():
    """Display list of users (Admin only)"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    users = User.query.all()
    return render_template('auth/users.html', users=users)

@user_bp.route('/users/add', methods=['GET', 'POST'])
@login_required
def add_user():
    """Add new user (Admin only)"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    if request.method == 'GET':
        return render_template('auth/add_user.html')
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', 'Staff')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        
        # Validation
        errors = []
        
        if not username:
            errors.append('Username is required')
        elif User.query.filter_by(username=username).first():
            errors.append('Username already exists')
        
        if not email:
            errors.append('Email is required')
        elif User.query.filter_by(email=email).first():
            errors.append('Email already exists')
        
        if not password:
            errors.append('Password is required')
        elif len(password) < 6:
            errors.append('Password must be at least 6 characters')
        elif password != confirm_password:
            errors.append('Passwords do not match')
        
        if not first_name:
            errors.append('First name is required')
        
        if not last_name:
            errors.append('Last name is required')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/add_user.html')
        
        # Create new user
        user = User(
            username=username,
            email=email,
            role=role,
            first_name=first_name,
            last_name=last_name
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash(f'User {username} created successfully', 'success')
        return redirect(url_for('user.users_list'))

@user_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    """Edit user (Admin only)"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'GET':
        return render_template('auth/edit_user.html', user=user)
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        role = request.form.get('role', 'Staff')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        is_active = request.form.get('is_active') == 'on'
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        
        if not email:
            errors.append('Email is required')
        elif email != user.email and User.query.filter_by(email=email).first():
            errors.append('Email already exists')
        
        if not first_name:
            errors.append('First name is required')
        
        if not last_name:
            errors.append('Last name is required')
        
        if password and password != confirm_password:
            errors.append('Passwords do not match')
        elif password and len(password) < 6:
            errors.append('Password must be at least 6 characters')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/edit_user.html', user=user)
        
        # Update user
        user.email = email
        user.role = role
        user.first_name = first_name
        user.last_name = last_name
        user.is_active = is_active
        
        if password:
            user.set_password(password)
        
        db.session.commit()
        
        flash(f'User {user.username} updated successfully', 'success')
        return redirect(url_for('user.users_list'))

@user_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    """Delete user (Admin only)"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard.dashboard'))
    
    user = User.query.get_or_404(user_id)
    
    if user.user_id == current_user.user_id:
        flash('You cannot delete your own account', 'error')
        return redirect(url_for('user.users_list'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {username} deleted successfully', 'success')
    return redirect(url_for('user.users_list'))

@user_bp.route('/api/current-user')
@login_required
def get_current_user():
    """API endpoint to get current user info"""
    return jsonify({
        'success': True,
        'user': current_user.to_dict()
    })

@user_bp.route('/api/change-password', methods=['POST'])
@login_required
def change_password():
    """API endpoint to change user password"""
    current_password = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')
    
    if not current_user.check_password(current_password):
        return jsonify({
            'success': False,
            'message': 'Current password is incorrect'
        })
    
    if len(new_password) < 6:
        return jsonify({
            'success': False,
            'message': 'New password must be at least 6 characters'
        })
    
    if new_password != confirm_password:
        return jsonify({
            'success': False,
            'message': 'Passwords do not match'
        })
    
    current_user.set_password(new_password)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Password changed successfully'
    })
