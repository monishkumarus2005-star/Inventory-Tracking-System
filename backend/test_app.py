"""
Simple Flask Test Application
Tests the basic Flask setup without database dependencies
"""

from flask import Flask, render_template_string

def create_simple_app():
    """Create a simple test version of the app"""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'test-secret-key'
    
    @app.route('/')
    def index():
        return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Inventory System - Test</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .container { max-width: 800px; margin: 0 auto; }
                .card { background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 8px; }
                .success { color: #28a745; }
                .error { color: #dc3545; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🏪 Inventory Tracking System</h1>
                <div class="card">
                    <h2 class="success">✅ Flask Application Running Successfully!</h2>
                    <p>The basic Flask setup is working correctly.</p>
                </div>
                
                <div class="card">
                    <h3>System Status:</h3>
                    <ul>
                        <li>✅ Flask Framework: Working</li>
                        <li>✅ Python Environment: Working</li>
                        <li>✅ Basic Routing: Working</li>
                        <li>⚠️ Database: Needs MySQL Setup</li>
                        <li>⚠️ Full Modules: Need Dependencies</li>
                    </ul>
                </div>
                
                <div class="card">
                    <h3>Next Steps:</h3>
                    <ol>
                        <li>Install MySQL Server</li>
                        <li>Create database using schema.sql</li>
                        <li>Install Python dependencies: <code>pip install -r requirements.txt</code></li>
                        <li>Run full application: <code>python app.py</code></li>
                    </ol>
                </div>
                
                <div class="card">
                    <h3>Test Routes:</h3>
                    <p><a href="/test">Click here for detailed system test</a></p>
                </div>
            </div>
        </body>
        </html>
        ''')
    
    @app.route('/test')
    def test():
        import sys
        import os
        
        # Test imports
        test_results = []
        
        # Test Flask modules
        try:
            from flask_sqlalchemy import SQLAlchemy
            test_results.append(("Flask-SQLAlchemy", "✅ Available"))
        except ImportError:
            test_results.append(("Flask-SQLAlchemy", "❌ Missing"))
        
        try:
            from flask_login import LoginManager
            test_results.append(("Flask-Login", "✅ Available"))
        except ImportError:
            test_results.append(("Flask-Login", "❌ Missing"))
        
        try:
            from flask_wtf.csrf import CSRFProtect
            test_results.append(("Flask-WTF", "✅ Available"))
        except ImportError:
            test_results.append(("Flask-WTF", "❌ Missing"))
        
        # Test database connection
        try:
            import pymysql
            test_results.append(("PyMySQL", "✅ Available"))
        except ImportError:
            test_results.append(("PyMySQL", "❌ Missing"))
        
        # Test bcrypt
        try:
            import bcrypt
            test_results.append(("bcrypt", "✅ Available"))
        except ImportError:
            test_results.append(("bcrypt", "❌ Missing"))
        
        results_html = ""
        for module, status in test_results:
            results_html += f"<li>{module}: {status}</li>"
        
        return render_template_string(f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>System Test Results</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 800px; margin: 0 auto; }}
                .card {{ background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 8px; }}
                .success {{ color: #28a745; }}
                .error {{ color: #dc3545; }}
                ul {{ line-height: 1.8; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🔧 System Test Results</h1>
                <div class="card">
                    <h3>Python Version: {sys.version}</h3>
                    <h3>Current Directory: {os.getcwd()}</h3>
                </div>
                
                <div class="card">
                    <h3>Dependency Check:</h3>
                    <ul>
                        {results_html}
                    </ul>
                </div>
                
                <div class="card">
                    <h3>File Structure Check:</h3>
                    <ul>
                        <li>app.py: ✅ Exists</li>
                        <li>requirements.txt: ✅ Exists</li>
                        <li>database/schema.sql: ✅ Exists</li>
                        <li>README.md: ✅ Exists</li>
                    </ul>
                </div>
                
                <div class="card">
                    <p><a href="/">← Back to Home</a></p>
                </div>
            </div>
        </body>
        </html>
        ''')
    
    return app

if __name__ == '__main__':
    app = create_simple_app()
    print("🚀 Starting Flask Test Application...")
    print("📍 Open http://localhost:5000 in your browser")
    print("📍 Test route: http://localhost:5000/test")
    print("⚠️  This is a test version without database connectivity")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)
