-- Sample Data Insertion Script for Inventory Tracking System
-- This script populates the database with sample data for testing

USE inventory_tracking;

-- Insert sample users
INSERT INTO users (username, email, password_hash, role, first_name, last_name) VALUES
('john_staff', 'john@company.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.s5uO9G', 'Staff', 'John', 'Smith'),
('jane_staff', 'jane@company.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.s5uO9G', 'Staff', 'Jane', 'Doe'),
('mike_manager', 'mike@company.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.s5uO9G', 'Admin', 'Mike', 'Johnson');

-- Insert sample products
INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES
('Laptop Dell XPS 15', 1, 25, 'pieces', '2024-01-15', '2025-01-15', 5, 50, 1299.99, 'Dell Technologies', 'High-performance laptop with 16GB RAM and 512GB SSD', 1),
('Wireless Mouse Logitech', 1, 150, 'pieces', '2023-06-01', '2024-06-01', 20, 200, 29.99, 'Logitech', 'Ergonomic wireless mouse with USB receiver', 1),
('Office Paper A4', 5, 500, 'reams', '2023-12-01', '2025-12-01', 50, 1000, 15.99, 'Paper Corp', 'Quality A4 office paper, 500 sheets per ream', 1),
('Coffee Beans Premium', 2, 30, 'kg', '2024-01-01', '2024-07-01', 10, 100, 25.50, 'Coffee Roasters', 'Premium arabica coffee beans', 1),
('Milk Fresh', 2, 45, 'liters', '2024-01-20', '2024-02-10', 20, 80, 3.99, 'Local Dairy', 'Fresh whole milk', 1),
('Paracetamol 500mg', 3, 200, 'boxes', '2023-08-15', '2025-08-15', 50, 500, 8.99, 'Pharma Corp', 'Paracetamol tablets, 20 tablets per box', 1),
('Hand Sanitizer', 6, 80, 'bottles', '2023-11-01', '2024-11-01', 25, 150, 4.50, 'CleanCo', 'Alcohol-based hand sanitizer 500ml', 1),
('Face Masks', 6, 300, 'boxes', '2023-09-01', '2024-03-01', 100, 500, 12.99, 'MedSupply', 'Disposable face masks, 50 pieces per box', 1),
('Steel Rods', 7, 1000, 'kg', '2023-12-15', '2026-12-15', 200, 2000, 2.50, 'Metal Works', 'Steel rods for construction', 1),
('Plastic Containers', 8, 600, 'pieces', '2024-01-10', '2027-01-10', 100, 1000, 5.99, 'Container Co', 'Food-grade plastic containers', 1);

-- Insert some products that will trigger alerts
-- Near expiry products
INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES
('Yogurt Strawberry', 2, 25, 'cups', '2024-01-10', '2024-02-05', 15, 100, 2.50, 'Dairy Farm', 'Strawberry flavored yogurt cups', 1),
('Bread Whole Wheat', 2, 8, 'loaves', '2024-01-25', '2024-02-02', 10, 50, 3.99, 'Bakery Fresh', 'Whole wheat bread', 1);

-- Expired products
INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES
('Orange Juice', 2, 5, 'liters', '2023-12-01', '2024-01-15', 10, 50, 4.99, 'Juice Factory', 'Fresh orange juice', 1);

-- Low stock products
INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES
('Pens Blue', 5, 3, 'boxes', '2023-10-01', '2025-10-01', 10, 100, 7.99, 'Stationery Plus', 'Blue ballpoint pens, 12 pieces per box', 1);

-- Overstock products
INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES
('Notebooks', 5, 1500, 'pieces', '2023-11-01', '2025-11-01', 100, 800, 2.99, 'Paper Corp', 'Spiral notebooks, 200 pages', 1);

-- Insert sample stock movements
INSERT INTO stock_movements (product_id, movement_type, quantity, reference_number, reason, created_by) VALUES
(1, 'IN', 50, 'PO-2024-001', 'Initial stock purchase', 1),
(1, 'OUT', 25, 'SO-2024-001', 'Sold to customer', 2),
(2, 'IN', 200, 'PO-2024-002', 'Bulk purchase', 1),
(3, 'IN', 100, 'PO-2024-003', 'Monthly supply', 1),
(4, 'OUT', 20, 'SO-2024-002', 'Office consumption', 3),
(5, 'IN', 50, 'PO-2024-004', 'Weekly delivery', 1);

-- Insert sample alerts
INSERT INTO alerts (product_id, alert_type, message, severity, is_read, is_resolved) VALUES
(12, 'Low Stock', 'Product "Pens Blue" is below minimum stock level. Current: 3, Minimum: 10', 'Medium', FALSE, FALSE),
(13, 'Overstock', 'Product "Notebooks" exceeds maximum stock level. Current: 1500, Maximum: 800', 'Low', FALSE, FALSE),
(11, 'Expired', 'Product "Orange Juice" has expired. Expiry date: 2024-01-15', 'High', FALSE, FALSE),
(9, 'Near Expiry', 'Product "Yogurt Strawberry" will expire in 10 days. Expiry date: 2024-02-05', 'Medium', FALSE, FALSE);

-- Update product statuses based on current conditions
UPDATE products SET status = 'Low Stock' WHERE product_id = 12;
UPDATE products SET status = 'Overstock' WHERE product_id = 13;
UPDATE products SET status = 'Expired' WHERE product_id = 11;
UPDATE products SET status = 'Near Expiry' WHERE product_id = 9;
