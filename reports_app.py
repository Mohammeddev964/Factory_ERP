from flask import Flask, jsonify, request
import sqlite3
from datetime import datetime
import os
import calendar

app = Flask(__name__)
DB_FILE = 'factory_erp_iraq.db'

SECRET_PASSWORD = os.environ.get("SYSTEM_PASSWORD", "740241ASD")
# ============================================
# ============================================
# دوال الصلاحيات المتقدمة (RBAC + Multi-Factory)
# ============================================
def get_user_info_from_header():
    """ترجع قاموس يحتوي على role و factory_name للمستخدم، أو None."""
    pwd = request.headers.get('X-System-Password')
    if pwd == SECRET_PASSWORD:
        return {'role': 'مدير', 'factory': 'all'}
    with get_db_connection() as conn:
        user = conn.execute("SELECT role, factory_name FROM system_users WHERE password = ?", (pwd,)).fetchone()
        if user:
            return {'role': user[0], 'factory': user[1] or 'all'}
    return None

def require_permission(required_role=None, check_factory=True):
    """
    ديكوراتور للتحقق من الصلاحيات.
    - required_role: 'مدير' أو 'إداري' أو None (أي دور).
    - check_factory: إذا كان True، يتحقق من أن المستخدم لديه صلاحية على المصنع المطلوب.
    """
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_info = get_user_info_from_header()
            if not user_info:
                return jsonify({"error": "غير مصرح لك"}), 401
            
            role = user_info['role']
            factory = user_info['factory']
            
            # 1. التحقق من الدور المطلوب
            if required_role and role != required_role and role != 'مدير':
                # إذا كان الدور المطلوب 'مدير'، نسمح للمدير فقط (أو الأساسي)
                # إذا كان الدور المطلوب 'إداري'، نسمح للإداري والمدير
                if required_role == 'مدير' and role != 'مدير':
                    return jsonify({"error": "صلاحيات غير كافية (مدير مطلوب)"}), 403
                elif required_role == 'إداري' and role not in ['مدير', 'إداري']:
                    return jsonify({"error": "صلاحيات غير كافية (إداري مطلوب)"}), 403
            
            # 2. تمرير معلومات المستخدم إلى الدالة (لتستخدمها في التصفية)
            # نضيفها كـ g.user_info لتكون متاحة في كل نقطة نهاية
            from flask import g
            g.user_info = user_info
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator
# --- دوال قاعدة البيانات ---
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = 1")
    return conn

def init_db():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("ALTER TABLE system_users ADD COLUMN factory_name TEXT DEFAULT 'all'")
        except:
            pass

        cursor.execute('''CREATE TABLE IF NOT EXISTS system_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT UNIQUE,
            role TEXT,
            factory_name TEXT DEFAULT 'all'
        )''')
        cursor.execute("INSERT OR IGNORE INTO system_users (username, password, role, factory_name) VALUES ('المدير الأساسي', '1234', 'مدير', 'all')")
        cursor.execute("INSERT OR IGNORE INTO system_users (username, password, role, factory_name) VALUES ('مدير نجوم', 'نجوم@2025', 'مدير', 'معمل النجوم')")
        cursor.execute("INSERT OR IGNORE INTO system_users (username, password, role, factory_name) VALUES ('مدير مينا', 'مينا@2025', 'مدير', 'معمل مينا')")
        cursor.execute("INSERT OR IGNORE INTO system_users (username, password, role, factory_name) VALUES ('إداري نجوم', 'اداري_نجوم', 'إداري', 'معمل النجوم')")
        cursor.execute("INSERT OR IGNORE INTO system_users (username, password, role, factory_name) VALUES ('إداري مينا', 'اداري_مينا', 'إداري', 'معمل مينا')")

        cursor.execute('''CREATE TABLE IF NOT EXISTS main_safe (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            amount REAL,
            description TEXT,
            user_name TEXT,
            current_balance REAL,
            destination TEXT,
            year_filter INTEGER DEFAULT 2026
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS safes_wallets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        )''')
        cursor.executemany("INSERT OR IGNORE INTO safes_wallets (name) VALUES (?)", [
            ('الخزنة الرئيسية',), ('الخزنة الفرعية',), ('منفذ الاقاليم',), ('آجل/ذمة',)
        ])
        
        # المخازن
        cursor.execute("PRAGMA table_info(raw_materials)")
        cols = [info[1] for info in cursor.fetchall()]
        if 'factory_name' not in cols and len(cols) > 0:
            cursor.execute("ALTER TABLE raw_materials RENAME TO raw_materials_old")
            cursor.execute('''CREATE TABLE raw_materials (
                material_id INTEGER PRIMARY KEY AUTOINCREMENT, 
                material_name TEXT, 
                factory_name TEXT DEFAULT 'معمل النجوم', 
                unit_type TEXT, 
                current_stock REAL, 
                reorder_level REAL DEFAULT 10, 
                UNIQUE(material_name, factory_name)
            )''')
            cursor.execute("INSERT INTO raw_materials (material_name, unit_type, current_stock, reorder_level) SELECT material_name, unit_type, current_stock, reorder_level FROM raw_materials_old")
            cursor.execute("DROP TABLE raw_materials_old")
            
            cursor.execute("ALTER TABLE finished_goods RENAME TO finished_goods_old")
            cursor.execute('''CREATE TABLE finished_goods (
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                cup_size TEXT, 
                factory_name TEXT DEFAULT 'معمل النجوم', 
                stock_in_cartons INTEGER DEFAULT 0, 
                reorder_level REAL DEFAULT 100, 
                UNIQUE(cup_size, factory_name)
            )''')
            cursor.execute("INSERT INTO finished_goods (cup_size, stock_in_cartons) SELECT cup_size, stock_in_cartons FROM finished_goods_old")
            cursor.execute("DROP TABLE finished_goods_old")
            
            try:
                cursor.execute("ALTER TABLE sales_items ADD COLUMN factory_source TEXT DEFAULT 'معمل النجوم'")
            except:
                pass
            try:
                cursor.execute("ALTER TABLE purchase_items ADD COLUMN factory_destination TEXT DEFAULT 'معمل النجوم'")
            except:
                pass
            try:
                cursor.execute("ALTER TABLE production_reports ADD COLUMN factory_name TEXT DEFAULT 'معمل النجوم'")
            except:
                pass
        else:
            cursor.execute('''CREATE TABLE IF NOT EXISTS raw_materials (
                material_id INTEGER PRIMARY KEY AUTOINCREMENT, 
                material_name TEXT, 
                factory_name TEXT DEFAULT 'معمل النجوم', 
                unit_type TEXT, 
                current_stock REAL, 
                reorder_level REAL DEFAULT 10, 
                UNIQUE(material_name, factory_name)
            )''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS finished_goods (
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                cup_size TEXT, 
                factory_name TEXT DEFAULT 'معمل النجوم', 
                stock_in_cartons INTEGER DEFAULT 0, 
                reorder_level REAL DEFAULT 100, 
                UNIQUE(cup_size, factory_name)
            )''')
        
        # الجداول الأخرى
        cursor.execute('''CREATE TABLE IF NOT EXISTS sales_orders (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            customer_name TEXT, 
            items_summary TEXT, 
            total_price_iqd REAL, 
            amount_paid_iqd REAL, 
            driver_name TEXT, 
            car_number TEXT, 
            sale_date TEXT, 
            year_filter INTEGER DEFAULT 2026
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS purchase_orders (
            purchase_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            supplier_name TEXT, 
            items_summary TEXT, 
            total_cost_iqd REAL, 
            amount_paid_iqd REAL, 
            purchase_date TEXT, 
            source_wallet TEXT, 
            year_filter INTEGER DEFAULT 2026,
            shipping_fees REAL DEFAULT 0, 
            customs_fees REAL DEFAULT 0, 
            transport_fees REAL DEFAULT 0, 
            unloading_fees REAL DEFAULT 0
        )''')
        
        try:
            cursor.execute("ALTER TABLE purchase_orders ADD COLUMN purchase_category TEXT DEFAULT 'خامات'")
        except:
            pass
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS production_reports (
            prod_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            shift_type TEXT, 
            cup_size TEXT, 
            carton_type TEXT, 
            total_produced INTEGER, 
            waste_qty REAL DEFAULT 0, 
            report_date TEXT, 
            year_filter INTEGER, 
            factory_name TEXT DEFAULT 'معمل النجوم'
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS customer_receipts (
            receipt_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            customer_name TEXT, 
            amount REAL, 
            payment_method TEXT, 
            deposit_to TEXT, 
            record_date TEXT, 
            year_filter INTEGER
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS sales_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            sale_id INTEGER, 
            cup_size TEXT, 
            qty INTEGER, 
            price_per_unit REAL, 
            factory_source TEXT DEFAULT 'معمل النجوم'
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS purchase_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            purchase_id INTEGER, 
            material_name TEXT, 
            qty REAL, 
            price_per_unit REAL, 
            cup_size TEXT DEFAULT '', 
            brand TEXT DEFAULT '', 
            factory_destination TEXT DEFAULT 'معمل النجوم'
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            name TEXT UNIQUE, 
            phone TEXT DEFAULT '', 
            city TEXT DEFAULT ''
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            name TEXT UNIQUE, 
            phone TEXT DEFAULT '', 
            city TEXT DEFAULT ''
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS employees (
            emp_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            name TEXT UNIQUE, 
            job_title TEXT, 
            daily_rate REAL, 
            salary_type TEXT DEFAULT 'يومي'
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS attendance (
            att_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            emp_id INTEGER, 
            record_date TEXT, 
            status_code TEXT, 
            ot_hours REAL DEFAULT 0, 
            ot_manual_amount REAL DEFAULT 0, 
            month_filter TEXT, 
            year_filter INTEGER
        )''')
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS expenses (
            exp_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            amount REAL, 
            category TEXT, 
            factory_allocation TEXT, 
            wallet_source TEXT, 
            description TEXT, 
            exp_date TEXT, 
            year_filter INTEGER DEFAULT 2026
        )''')
        
        # تحديثات الحقول
        try:
            cursor.execute("ALTER TABLE attendance ADD COLUMN advance_amount REAL DEFAULT 0")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE customer_receipts ADD COLUMN factory_allocation TEXT DEFAULT 'عام'")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE finished_goods ADD COLUMN reorder_level REAL DEFAULT 100")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE raw_materials ADD COLUMN reorder_level REAL DEFAULT 10")
        except:
            pass
        
        conn.commit()

def verify_pass_header():
    pwd = request.headers.get('X-System-Password')
    if pwd == SECRET_PASSWORD: return True
    with get_db_connection() as conn:
        user = conn.execute("SELECT id FROM system_users WHERE password = ?", (pwd,)).fetchone()
        if user: return True
    return False

# --- مسارات الـ API ---
@app.route('/api/auth/verify', methods=['POST'])
def check_login():
    pwd = request.json.get('password')
    if pwd == SECRET_PASSWORD: return jsonify({"status": "success", "role": "مدير", "factory": "all"})
    with get_db_connection() as conn:
        user = conn.execute("SELECT role, factory_name FROM system_users WHERE password = ?", (pwd,)).fetchone()
        if user: return jsonify({"status": "success", "role": user[0], "factory": user[1] or "all"})
    return jsonify({"status": "error", "message": "الرمز السري غير صحيح ❌"})

@app.route('/api/users/get', methods=['GET'])
def get_users():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    with get_db_connection() as conn:
        users = [{"id": r[0], "username": r[1], "password": r[2], "role": r[3]} for r in conn.execute("SELECT id, username, password, role FROM system_users").fetchall()]
        return jsonify({"users": users})

@app.route('/api/users/save', methods=['POST'])
def save_user():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    try:
        with get_db_connection() as conn:
            conn.execute("INSERT INTO system_users (username, password, role) VALUES (?, ?, ?)", (data['username'], data['password'], data['role']))
            conn.commit()
            return jsonify({"status": "success", "message": "تم حفظ المستخدم ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": "اسم المستخدم أو الرمز السري موجود مسبقاً"}), 500

@app.route('/api/users/delete', methods=['POST'])
def delete_user():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    try:
        with get_db_connection() as conn:
            conn.execute("DELETE FROM system_users WHERE id=?", (data['id'],))
            conn.commit()
            return jsonify({"status": "success", "message": "تم حذف المستخدم ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/wallets/get', methods=['GET'])
def get_wallets():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    try:
        with get_db_connection() as conn:
            wallets = [r[0] for r in conn.execute("SELECT name FROM safes_wallets ORDER BY id").fetchall()]
            return jsonify({"wallets": wallets})
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route('/api/wallets/add', methods=['POST'])
def add_wallet():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    name = request.json.get('name', '').strip()
    if not name: return jsonify({"status": "error", "message": "الاسم مطلوب"}), 400
    try:
        with get_db_connection() as conn:
            conn.execute("INSERT INTO safes_wallets (name) VALUES (?)", (name,))
            conn.commit()
            return jsonify({"status": "success", "message": "تمت الإضافة بنجاح ✔️"})
    except sqlite3.IntegrityError: return jsonify({"status": "error", "message": "موجود مسبقاً ❌"}), 400

@app.route('/api/wallets/transfer', methods=['POST'])
def transfer_wallet():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    w_from, w_to, amount, note = data['from'], data['to'], float(data['amount']), data.get('note', '')
    date_str = data.get('date') or datetime.now().strftime("%Y-%m-%d")
    year = int(date_str.split('-')[0])
    
    if amount <= 0 or w_from == w_to: return jsonify({"status": "error", "message": "البيانات غير صحيحة"})
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
            current_bal = (cursor.fetchone() or [0.0])[0]
            
            cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('Out', ?, ?, 'نظام الحسابات', ?, ?, ?)",
                           (amount, f"تحويل صادر إلى {w_to} بتاريخ {date_str} - {note}", current_bal, w_from, year))
                           
            cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'نظام الحسابات', ?, ?, ?)",
                           (amount, f"تحويل وارد من {w_from} بتاريخ {date_str} - {note}", current_bal, w_to, year))
            conn.commit()
            return jsonify({"status": "success", "message": "تم تحويل الرصيد بنجاح ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/contacts/get', methods=['GET'])
def get_contacts():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    with get_db_connection() as conn:
        customers = [{"id": r[0], "name": r[1], "phone": r[2] or '', "city": r[3] or ''} for r in conn.execute("SELECT id, name, phone, city FROM customers ORDER BY id").fetchall()]
        suppliers = [{"id": r[0], "name": r[1], "phone": r[2] or '', "city": r[3] or ''} for r in conn.execute("SELECT id, name, phone, city FROM suppliers ORDER BY id").fetchall()]
        return jsonify({"customers": customers, "suppliers": suppliers})

@app.route('/api/contacts/save', methods=['POST'])
def save_contact():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    c_type, action, name, c_id = data['type'], data['action'], data['name'].strip(), data.get('id')
    phone, city = data.get('phone', '').strip(), data.get('city', '').strip()
    table = "customers" if c_type == 'customer' else "suppliers"
    try:
        with get_db_connection() as conn:
            if action == 'add': conn.execute(f"INSERT INTO {table} (name, phone, city) VALUES (?, ?, ?)", (name, phone, city))
            elif action == 'edit' and c_id: conn.execute(f"UPDATE {table} SET name = ?, phone = ?, city = ? WHERE id = ?", (name, phone, city, c_id))
            conn.commit()
            return jsonify({"status": "success", "message": "تم الحفظ بنجاح ✔️"})
    except sqlite3.IntegrityError: return jsonify({"status": "error", "message": "الاسم موجود مسبقاً ❌"}), 400

@app.route('/api/inventory/raw_materials/manage', methods=['POST'])
def manage_raw_material():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    action, old_name, new_name, unit = data.get('action'), data.get('old_name'), data.get('new_name', '').strip(), data.get('unit', '').strip()
    try:
        with get_db_connection() as conn:
            if action == 'add':
                conn.execute("INSERT INTO raw_materials (material_name, factory_name, unit_type, current_stock, reorder_level) VALUES (?, 'معمل النجوم', ?, 0, 10)", (new_name, unit))
                conn.execute("INSERT INTO raw_materials (material_name, factory_name, unit_type, current_stock, reorder_level) VALUES (?, 'معمل مينا', ?, 0, 10)", (new_name, unit))
            elif action == 'edit':
                conn.execute("UPDATE raw_materials SET material_name = ?, unit_type = ? WHERE material_name = ?", (new_name, unit, old_name))
            elif action == 'delete':
                conn.execute("DELETE FROM raw_materials WHERE material_name = ?", (old_name,))
            conn.commit()
            return jsonify({"status": "success", "message": "تم التحديث بنجاح ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/inventory/get', methods=['GET'])
@require_permission()
def get_inventory():
    user_factory = get_user_factory()
    with get_db_connection() as conn:
        # تصفية المواد الخام
        if user_factory != 'all':
            raw = [{"name": r[0], "factory": r[1], "unit": r[2], "stock": r[3], "reorder": r[4] or 0} 
                   for r in conn.execute("SELECT material_name, factory_name, unit_type, current_stock, reorder_level FROM raw_materials WHERE factory_name = ? ORDER BY material_name", (user_factory,)).fetchall()]
            finished = [{"size": r[0], "factory": r[1], "stock": r[2], "reorder": r[3] or 0} 
                        for r in conn.execute("SELECT cup_size, factory_name, stock_in_cartons, reorder_level FROM finished_goods WHERE factory_name = ? ORDER BY cup_size", (user_factory,)).fetchall()]
        else:
            raw = [{"name": r[0], "factory": r[1], "unit": r[2], "stock": r[3], "reorder": r[4] or 0} 
                   for r in conn.execute("SELECT material_name, factory_name, unit_type, current_stock, reorder_level FROM raw_materials ORDER BY material_name").fetchall()]
            finished = [{"size": r[0], "factory": r[1], "stock": r[2], "reorder": r[3] or 0} 
                        for r in conn.execute("SELECT cup_size, factory_name, stock_in_cartons, reorder_level FROM finished_goods ORDER BY cup_size").fetchall()]
        return jsonify({"raw": raw, "finished": finished})

@app.route('/api/inventory/set_reorder', methods=['POST'])
def set_reorder_level():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    try:
        with get_db_connection() as conn:
            if data['type'] == 'raw': conn.execute("UPDATE raw_materials SET reorder_level = ? WHERE material_name = ? AND factory_name = ?", (data['level'], data['name'], data['factory']))
            else: conn.execute("UPDATE finished_goods SET reorder_level = ? WHERE cup_size = ? AND factory_name = ?", (data['level'], data['name'], data['factory']))
            conn.commit()
            return jsonify({"status": "success", "message": "تم تحديث المؤشر بنجاح"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/inventory/adjust', methods=['POST'])
def adjust_inventory():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    inv_type, item_name, factory, add_qty = data['type'], data['name'], data['factory'], float(data['qty'])
    with get_db_connection() as conn:
        if inv_type == 'raw': conn.execute("UPDATE raw_materials SET current_stock = current_stock + ? WHERE material_name = ? AND factory_name = ?", (add_qty, item_name, factory))
        else: conn.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons + ? WHERE cup_size = ? AND factory_name = ?", (int(add_qty), item_name, factory))
        conn.commit()
        return jsonify({"status": "success", "message": f"تمت التسوية بنجاح ✔️"})

@app.route('/api/sales/invoice_multi', methods=['POST'])
def create_invoice_multi():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    items = data.get('items', [])
    total_price, paid = float(data['total_price']), float(data['paid'])
    sale_date = data.get('date') or datetime.now().strftime("%Y-%m-%d")
    current_year = int(sale_date.split('-')[0])
    
    agg_summary = {}
    for item in items:
        size, qty = item['size'], int(item['qty'])
        if qty > 0: agg_summary[size] = agg_summary.get(size, 0) + qty
    summary_parts = [f"{size} ({q} كارتون)" for size, q in agg_summary.items()]
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO sales_orders (customer_name, items_summary, total_price_iqd, amount_paid_iqd, driver_name, car_number, sale_date, year_filter) VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                (data['customer'], " + ".join(summary_parts), total_price, paid, data['driver'], data['car_no'], sale_date, current_year))
            sale_id = cursor.lastrowid
            
            for item in items:
                size, qty, price, factory = item['size'], int(item['qty']), float(item['price']), item['factory']
                if qty <= 0: continue
                cursor.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons - ? WHERE cup_size = ? AND factory_name = ?", (qty, size, factory))
                cursor.execute("INSERT INTO sales_items (sale_id, cup_size, qty, price_per_unit, factory_source) VALUES (?, ?, ?, ?, ?)", (sale_id, size, qty, price, factory))
            
            if paid > 0:
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'نظام المبيعات', ?, 'الخزنة الرئيسية', ?)",
                               (paid, f"دفعة فاتورة #{sale_id} للعميل {data['customer']}", current_bal + paid, current_year))
            conn.commit()
            return jsonify({"status": "success", "invoice_id": sale_id})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/sales/list_by_period', methods=['GET'])
@require_permission(required_role='مدير')  # المدير فقط (أو الأساسي)
def list_sales_by_period():
    user_factory = get_user_factory()
    date_from, date_to = request.args.get('from'), request.args.get('to')
    factory = request.args.get('factory', '')
    customer = request.args.get('customer', '')
    
    # إذا كان المستخدم ليس 'all'، نتجاهل filter المرسل ونستخدم معمله
    if user_factory != 'all':
        factory = user_factory
    
    with get_db_connection() as conn:
        query = "SELECT sale_id, sale_date, customer_name, amount_paid_iqd, driver_name, car_number, items_summary, total_price_iqd FROM sales_orders WHERE sale_date BETWEEN ? AND ?"
        params = [date_from, date_to]
        if customer:
            query += " AND customer_name = ?"
            params.append(customer)
        query += " ORDER BY sale_date DESC"
        
        orders = conn.execute(query, tuple(params)).fetchall()
        if not orders: return jsonify({"records": []})

        if factory:
            o_ids = [o[0] for o in orders]
            q_marks = ",".join(["?"] * len(o_ids))
            items = conn.execute(f"SELECT sale_id, cup_size, qty, price_per_unit FROM sales_items WHERE factory_source = ? AND sale_id IN ({q_marks})", [factory] + o_ids).fetchall()
            
            sale_details = {}
            for s_id, size, qty, price in items:
                if s_id not in sale_details: sale_details[s_id] = {'summary': [], 'total': 0}
                sale_details[s_id]['summary'].append(f"{size} ({qty} كارتون)")
                sale_details[s_id]['total'] += (qty * price)
                
            records = []
            for r in orders:
                s_id = r[0]
                if s_id in sale_details:
                    records.append({ "id": s_id, "date": r[1], "customer": r[2], "summary": f"📦 (جزئي من {factory}): " + " + ".join(sale_details[s_id]['summary']), "total": sale_details[s_id]['total'], "paid": r[3], "driver": r[4], "car": r[5] })
            return jsonify({"records": records})
        else:
            records = [{"id": r[0], "date": r[1], "customer": r[2], "summary": r[6], "total": r[7], "paid": r[3], "driver": r[4], "car": r[5]} for r in orders]
            return jsonify({"records": records})

@app.route('/api/sales/details', methods=['GET'])
@require_permission(required_role='مدير')
def get_sale_details():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    sale_id = request.args.get('id')
    with get_db_connection() as conn:
        sale = conn.execute("SELECT customer_name, driver_name, car_number, sale_date, amount_paid_iqd, total_price_iqd, items_summary FROM sales_orders WHERE sale_id = ?", (sale_id,)).fetchone()
        items = conn.execute("SELECT cup_size, qty, price_per_unit, factory_source FROM sales_items WHERE sale_id = ?", (sale_id,)).fetchall()
        return jsonify({"sale": sale, "items": items})

@app.route('/api/sales/delete', methods=['POST'])
@require_permission(required_role='مدير')
def delete_sale():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    sale_id = request.json.get('id')
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT cup_size, qty, factory_source FROM sales_items WHERE sale_id = ?", (sale_id,))
            for item in cursor.fetchall():
                cursor.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons + ? WHERE cup_size = ? AND factory_name = ?", (item[1], item[0], item[2]))
            
            cursor.execute("SELECT amount_paid_iqd, customer_name, year_filter FROM sales_orders WHERE sale_id = ?", (sale_id,))
            sale_data = cursor.fetchone()
            if sale_data and sale_data[0] > 0:
                paid = sale_data[0]
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('Out', ?, ?, 'نظام المبيعات', ?, 'الخزنة الرئيسية', ?)",
                               (paid, f"إلغاء فاتورة مبيعات #{sale_id} للعميل {sale_data[1]}", current_bal - paid, sale_data[2]))

            cursor.execute("DELETE FROM sales_items WHERE sale_id = ?", (sale_id,))
            cursor.execute("DELETE FROM sales_orders WHERE sale_id = ?", (sale_id,))
            conn.commit()
            return jsonify({"status": "success", "message": "تم الحذف واسترجاع الأكواب لمخازنها والمبالغ للخزنة"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/sales/update', methods=['POST'])
@require_permission(required_role='مدير')
def update_sale():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    sale_id, new_paid, new_date = data['id'], float(data['paid']), data['date']
    new_year = int(new_date.split('-')[0])
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT amount_paid_iqd, customer_name FROM sales_orders WHERE sale_id = ?", (sale_id,))
            old_data = cursor.fetchone()
            diff = new_paid - old_data[0]
            if diff != 0:
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                t_type = 'In' if diff > 0 else 'Out'
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES (?, ?, ?, 'نظام المبيعات', ?, 'الخزنة الرئيسية', ?)",
                               (t_type, abs(diff), f"تعديل دفعة فاتورة مبيعات #{sale_id} للعميل {old_data[1]}", current_bal + diff, new_year))
            cursor.execute("UPDATE sales_orders SET amount_paid_iqd = ?, sale_date = ?, year_filter = ? WHERE sale_id = ?", (new_paid, new_date, new_year, sale_id))
            conn.commit()
            return jsonify({"status": "success", "message": "تم تعديل الفاتورة بنجاح"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/purchases/invoice_multi', methods=['POST'])
def create_purchase_multi():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    items, fees = data.get('items', []), data.get('fees', {})
    category = data.get('category', 'خامات')
    raw_materials_iqd = float(data['total_cost_iqd'])
    total_fees = float(fees.get('shipping', 0)) + float(fees.get('customs', 0)) + float(fees.get('transport', 0)) + float(fees.get('unloading', 0))
    final_total_iqd = raw_materials_iqd + total_fees
    paid_iqd = float(data.get('paid_iqd', 0))
    p_date = data.get('date') or datetime.now().strftime("%Y-%m-%d")
    source_wallet, current_year = data.get('source_wallet', 'الخزنة الرئيسية'), int(p_date.split('-')[0])
    summary_parts = []
    paid_splits = data.get('paid_splits')  # قائمة التقسيمات الجديدة للدفع
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO purchase_orders 
                (supplier_name, items_summary, total_cost_iqd, amount_paid_iqd, purchase_date, source_wallet, year_filter, 
                shipping_fees, customs_fees, transport_fees, unloading_fees, purchase_category) VALUES (?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                (data['supplier'], final_total_iqd, paid_iqd, p_date, source_wallet, current_year, fees.get('shipping', 0), fees.get('customs', 0), fees.get('transport', 0), fees.get('unloading', 0), category))
            purchase_id = cursor.lastrowid
            
            for item in items:
                mat_name, qty, unit, price, factory = item['material'], float(item['qty']), item['unit'], float(item['price_iqd']), item['factory']
                size, brand = item.get('size', ''), item.get('brand', '')
                if qty <= 0: continue
                sum_text = f"{mat_name}" + (f" ({size})" if size else "") + (f" [{brand}]" if brand else "") + f" - {qty} {unit}"
                summary_parts.append(sum_text)
                
                cursor.execute("UPDATE raw_materials SET current_stock = current_stock + ? WHERE material_name = ? AND factory_name = ?", (qty, mat_name, factory))
                cursor.execute("INSERT INTO purchase_items (purchase_id, material_name, qty, price_per_unit, cup_size, brand, factory_destination) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                               (purchase_id, mat_name, qty, price, size, brand, factory))
                               
            cursor.execute("UPDATE purchase_orders SET items_summary = ? WHERE purchase_id = ?", (" + ".join(summary_parts), purchase_id))
            
            # ---- طريقة الدفع بالتقسيم (الجديدة) ----
            if paid_splits and len(paid_splits) > 1:
                total_paid_split = sum(float(s['amount']) for s in paid_splits)
                if abs(total_paid_split - paid_iqd) > 0.01:
                    return jsonify({"status": "error", "message": "مجموع التقسيمات لا يساوي المبلغ المدفوع"}), 400
                
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                new_bal = current_bal
                
                for split in paid_splits:
                    split_amt = float(split['amount'])
                    split_factory = split['factory']
                    if split_amt <= 0: continue
                    
                    new_bal -= split_amt
                    cursor.execute("""INSERT INTO main_safe 
                        (type, amount, description, user_name, current_balance, destination, year_filter) 
                        VALUES ('Out', ?, ?, 'نظام المشتريات (تقسيم)', ?, ?, ?)""", 
                        (split_amt, f"دفعة مشتريات #{purchase_id} للمورد {data['supplier']} - {split_factory}", new_bal, source_wallet, current_year))
                
                conn.commit()
                return jsonify({"status": "success", "purchase_id": purchase_id})
            
            # ---- الطريقة القديمة (دفعة واحدة) ----
            if paid_iqd > 0:
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('Out', ?, ?, 'نظام المشتريات', ?, ?, ?)",
                               (paid_iqd, f"مسدد فاتورة مشتريات ({category}) #{purchase_id} للمورد {data['supplier']}", current_bal - paid_iqd, source_wallet, current_year))
            conn.commit()
            return jsonify({"status": "success", "purchase_id": purchase_id})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500
@app.route('/api/purchases/list_by_period', methods=['GET'])
def list_purchases_by_period():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    date_from, date_to = request.args.get('from'), request.args.get('to')
    factory = request.args.get('factory', '')
    supplier = request.args.get('supplier', '')
    
    with get_db_connection() as conn:
        query = "SELECT purchase_id, purchase_date, supplier_name, amount_paid_iqd, source_wallet, COALESCE(purchase_category, 'خامات'), items_summary, total_cost_iqd FROM purchase_orders WHERE purchase_date BETWEEN ? AND ?"
        params = [date_from, date_to]
        if supplier:
            query += " AND supplier_name = ?"
            params.append(supplier)
        query += " ORDER BY purchase_date DESC"
        
        orders = conn.execute(query, tuple(params)).fetchall()
        if not orders: return jsonify({"records": []})

        if factory:
            o_ids = [o[0] for o in orders]
            q_marks = ",".join(["?"] * len(o_ids))
            items = conn.execute(f"SELECT purchase_id, material_name, qty, price_per_unit FROM purchase_items WHERE factory_destination = ? AND purchase_id IN ({q_marks})", [factory] + o_ids).fetchall()
            
            purch_details = {}
            for p_id, mat, qty, price in items:
                if p_id not in purch_details: purch_details[p_id] = {'summary': [], 'total': 0}
                purch_details[p_id]['summary'].append(f"{mat} ({qty})")
                purch_details[p_id]['total'] += (qty * price)
                
            records = []
            for r in orders:
                p_id = r[0]
                if p_id in purch_details:
                    records.append({ "id": p_id, "date": r[1], "supplier": r[2], "summary": f"🛒 (جزئي إلى {factory}) [{r[5]}]: " + " + ".join(purch_details[p_id]['summary']), "total": purch_details[p_id]['total'], "paid": r[3], "wallet": r[4] })
            return jsonify({"records": records})
        else:
            records = [{"id": r[0], "date": r[1], "supplier": r[2], "summary": f"[{r[5]}] " + r[6], "total": r[7], "paid": r[3], "wallet": r[4]} for r in orders]
            return jsonify({"records": records})

@app.route('/api/purchases/details', methods=['GET'])
def get_purchase_details():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    purchase_id = request.args.get('id')
    with get_db_connection() as conn:
        purch = conn.execute("SELECT supplier_name, source_wallet, purchase_date, amount_paid_iqd, shipping_fees, customs_fees, transport_fees, unloading_fees, total_cost_iqd, items_summary FROM purchase_orders WHERE purchase_id = ?", (purchase_id,)).fetchone()
        items = conn.execute("SELECT material_name, qty, price_per_unit, cup_size, brand, factory_destination FROM purchase_items WHERE purchase_id = ?", (purchase_id,)).fetchall()
        return jsonify({"purchase": purch, "items": items})

@app.route('/api/purchases/delete', methods=['POST'])
def delete_purchase():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    purchase_id = request.json.get('id')
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT material_name, qty, factory_destination FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
            for item in cursor.fetchall():
                cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (item[1], item[0], item[2]))
            
            cursor.execute("SELECT amount_paid_iqd, supplier_name, year_filter, source_wallet FROM purchase_orders WHERE purchase_id = ?", (purchase_id,))
            p_data = cursor.fetchone()
            if p_data and p_data[0] > 0:
                paid = p_data[0]
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'نظام المشتريات', ?, ?, ?)",
                               (paid, f"إلغاء فاتورة مشتريات #{purchase_id} للمورد {p_data[1]}", current_bal + paid, p_data[3], p_data[2]))

            cursor.execute("DELETE FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
            cursor.execute("DELETE FROM purchase_orders WHERE purchase_id = ?", (purchase_id,))
            conn.commit()
            return jsonify({"status": "success", "message": "تم الحذف واسترجاع المخازن والرصيد بنجاح"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/purchases/update', methods=['POST'])
def update_purchase():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    purchase_id, new_paid, new_date, new_wallet = data['id'], float(data['paid']), data['date'], data['wallet']
    new_year = int(new_date.split('-')[0])
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT amount_paid_iqd, supplier_name, year_filter, source_wallet FROM purchase_orders WHERE purchase_id = ?", (purchase_id,))
            old_data = cursor.fetchone()
            diff = new_paid - old_data[0]
            if diff != 0 or old_data[3] != new_wallet:
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                if old_data[0] > 0:
                    current_bal += old_data[0]
                    cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'نظام المشتريات', ?, ?, ?)",
                                   (old_data[0], f"إلغاء دفعة سابقة لتعديل الفاتورة #{purchase_id}", current_bal, old_data[3], old_data[2]))
                if new_paid > 0:
                    current_bal -= new_paid
                    cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('Out', ?, ?, 'نظام المشتريات', ?, ?, ?)",
                                   (new_paid, f"تسجيل الدفعة المعدلة للفاتورة #{purchase_id}", current_bal, new_wallet, new_year))
            cursor.execute("UPDATE purchase_orders SET amount_paid_iqd = ?, purchase_date = ?, source_wallet = ?, year_filter = ? WHERE purchase_id = ?", (new_paid, new_date, new_wallet, new_year, purchase_id))
            conn.commit()
            return jsonify({"status": "success", "message": "تم التعديل بنجاح"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/expenses/add', methods=['POST'])
def add_expense():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    amount, category, factory, wallet = float(data['amount']), data['category'], data['factory'], data['wallet']
    desc, exp_date = data['description'], data['date']
    year = int(exp_date.split('-')[0])
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO expenses (amount, category, factory_allocation, wallet_source, description, exp_date, year_filter) VALUES (?, ?, ?, ?, ?, ?, ?)", (amount, category, factory, wallet, desc, exp_date, year))
            exp_id = cursor.lastrowid
            cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
            current_bal = (cursor.fetchone() or [0.0])[0]
            cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('Out', ?, ?, 'نظام المصاريف', ?, ?, ?)", (amount, f"مصروف ({category}): {desc} - {factory}", current_bal - amount, wallet, year))
            conn.commit()
            return jsonify({"status": "success", "message": "تم تسجيل المصروف ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/expenses/list', methods=['GET'])
def list_expenses():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    date_from, date_to = request.args.get('from'), request.args.get('to')
    with get_db_connection() as conn:
        records = [{"id": r[0], "date": r[1], "category": r[2], "factory": r[3], "amount": r[4], "wallet": r[5], "desc": r[6]} for r in conn.execute("SELECT exp_id, exp_date, category, factory_allocation, amount, wallet_source, description FROM expenses WHERE exp_date BETWEEN ? AND ? ORDER BY exp_date DESC", (date_from, date_to)).fetchall()]
        return jsonify({"records": records})

@app.route('/api/expenses/delete', methods=['POST'])
def delete_expense():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    exp_id = request.json.get('id')
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT amount, category, wallet_source, year_filter FROM expenses WHERE exp_id = ?", (exp_id,))
            exp_data = cursor.fetchone()
            if exp_data:
                amount, cat, wallet, year = exp_data
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'نظام المصاريف', ?, ?, ?)", (amount, f"إلغاء مصروف #{exp_id} ({cat})", current_bal + amount, wallet, year))
                cursor.execute("DELETE FROM expenses WHERE exp_id = ?", (exp_id,))
            conn.commit()
            return jsonify({"status": "success", "message": "تم حذف المصروف وإرجاع المبلغ ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/production/add_multi', methods=['POST'])
def add_production_multi():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    shift, prod_date, factory = data['shift'], data.get('date') or datetime.now().strftime("%Y-%m-%d"), data['factory']
    year = int(prod_date.split('-')[0])
    items = data.get('items', [])
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            for item in items:
                size, carton_type = item['size'], item['carton_type']
                qty, waste_kg = int(item['qty'] or 0), float(item.get('waste', 0))
                if qty <= 0 and waste_kg <= 0: continue
                if qty > 0: cursor.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons + ? WHERE cup_size = ? AND factory_name = ?", (qty, size, factory))
                if waste_kg > 0:
                    waste_tons = waste_kg / 1000.0
                    side_w, base_w = waste_tons * 0.80, waste_tons * 0.20
                    side_paper = ""
                    if size == '4oz': side_paper = 'ورق جانبي قياس 4oz (15PE, 150 gsm)'
                    elif size == '6oz': side_paper = 'ورق جانبي قياس 6oz (15PE, 160 gsm)'
                    elif size == '2.5oz': side_paper = 'ورق جانبي قياس 2.5oz (15PE, 140 gsm)'
                    base_paper = 'ورق قاعدي قياس 58MM'
                    if side_paper: cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (side_w, side_paper, factory))
                    cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (base_w, base_paper, factory))
                cursor.execute('''INSERT INTO production_reports (shift_type, cup_size, carton_type, total_produced, waste_qty, report_date, year_filter, factory_name) VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', (shift, size, carton_type, qty, waste_kg, prod_date, year, factory))
            conn.commit()
            return jsonify({"status": "success", "message": f"تم تسجيل الإنتاج ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/production/import_excel_bulk', methods=['POST'])
def import_production_excel_bulk():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    records, factory = data.get('records', []), data.get('factory')
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            for r in records:
                p_date = r.get('date', '').strip()
                shift, size, brand = r.get('shift', 'الشفت الصباحي').strip(), r.get('size', '4oz').strip(), r.get('brand', 'عادي').strip()
                qty, waste_kg = int(r.get('qty', 0)), float(r.get('waste', 0))
                if not p_date: continue
                year = int(p_date.split('-')[0])
                if qty > 0: cursor.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons + ? WHERE cup_size = ? AND factory_name = ?", (qty, size, factory))
                if waste_kg > 0:
                    waste_tons = waste_kg / 1000.0
                    side_w, base_w = waste_tons * 0.80, waste_tons * 0.20
                    side_paper = ""
                    if size == '4oz': side_paper = 'ورق جانبي قياس 4oz (15PE, 150 gsm)'
                    elif size == '6oz': side_paper = 'ورق جانبي قياس 6oz (15PE, 160 gsm)'
                    elif size == '2.5oz': side_paper = 'ورق جانبي قياس 2.5oz (15PE, 140 gsm)'
                    base_paper = 'ورق قاعدي قياس 58MM'
                    if side_paper: cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (side_w, side_paper, factory))
                    cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (base_w, base_paper, factory))
                cursor.execute('''INSERT INTO production_reports (shift_type, cup_size, carton_type, total_produced, waste_qty, report_date, year_filter, factory_name) VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', (shift, size, brand, qty, waste_kg, p_date, year, factory))
            conn.commit()
            return jsonify({"status": "success", "message": f"تم الاستيراد بنجاح ✔️"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/production/list_by_period', methods=['GET'])
def list_production_by_period():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    date_from, date_to = request.args.get('from'), request.args.get('to')
    with get_db_connection() as conn:
        records = [{"id": r[0], "date": r[1], "shift": r[2], "size": r[3], "brand": r[4], "qty": r[5], "waste": r[6], "factory": r[7]} for r in conn.execute("SELECT prod_id, report_date, shift_type, cup_size, carton_type, total_produced, waste_qty, factory_name FROM production_reports WHERE report_date BETWEEN ? AND ? ORDER BY report_date DESC", (date_from, date_to)).fetchall()]
        return jsonify({"records": records})

@app.route('/api/production/update', methods=['POST'])
def update_production():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    prod_id, new_qty, new_waste = data['id'], int(data['qty']), float(data['waste'])
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT cup_size, total_produced, waste_qty, factory_name FROM production_reports WHERE prod_id = ?", (prod_id,))
            old_data = cursor.fetchone()
            if not old_data: return jsonify({"status": "error", "message": "السجل غير موجود"}), 404
            size, old_qty, old_waste, factory = old_data[0], old_data[1], old_data[2], old_data[3]
            qty_diff = new_qty - old_qty
            waste_diff_kg = new_waste - old_waste
            cursor.execute("UPDATE finished_goods SET stock_in_cartons = stock_in_cartons + ? WHERE cup_size = ? AND factory_name = ?", (qty_diff, size, factory))
            if waste_diff_kg != 0:
                waste_tons = waste_diff_kg / 1000.0
                side_waste, base_waste = waste_tons * 0.80, waste_tons * 0.20
                side_paper_name = ""
                if size == '4oz': side_paper_name = 'ورق جانبي قياس 4oz (15PE, 150 gsm)'
                elif size == '6oz': side_paper_name = 'ورق جانبي قياس 6oz (15PE, 160 gsm)'
                elif size == '2.5oz': side_paper_name = 'ورق جانبي قياس 2.5oz (15PE, 140 gsm)'
                base_paper_name = 'ورق قاعدي قياس 58MM'
                if side_paper_name: cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (side_waste, side_paper_name, factory))
                cursor.execute("UPDATE raw_materials SET current_stock = current_stock - ? WHERE material_name = ? AND factory_name = ?", (base_waste, base_paper_name, factory))
            cursor.execute("UPDATE production_reports SET total_produced = ?, waste_qty = ? WHERE prod_id = ?", (new_qty, new_waste, prod_id))
            conn.commit()
            return jsonify({"status": "success", "message": f"تم تعديل السجل 🔄"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/reports/annual_data', methods=['GET'])
@require_permission(required_role='مدير')  # المدير فقط
def get_annual_data():
    user_factory = get_user_factory()
    year = request.args.get('year', default=2026, type=int)
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # إذا كان المستخدم ليس 'all'، نضيف شرط التصفية على جميع الاستعلامات
            factory_filter = ""
            if user_factory != 'all':
                factory_filter = f" AND factory_source = '{user_factory}'"
            
            # مبيعات
            s_row = cursor.execute(f"SELECT SUM(total_price_iqd), SUM(amount_paid_iqd) FROM sales_orders WHERE year_filter = ?", (year,)).fetchone()
            total_sales, paid_sales = s_row[0] or 0, s_row[1] or 0
            total_purchases = cursor.execute(f"SELECT SUM(total_cost_iqd) FROM purchase_orders WHERE year_filter = ?", (year,)).fetchone()[0] or 0
            total_expenses = cursor.execute(f"SELECT SUM(amount) FROM expenses WHERE year_filter = ?", (year,)).fetchone()[0] or 0
            
            # تفاصيل المبيعات (مرشحة حسب المصنع)
            if user_factory != 'all':
                sales_list = [{"customer": r[0], "summary": r[1], "total": r[2], "date": r[3]} for r in cursor.execute("SELECT customer_name, items_summary, total_price_iqd, sale_date FROM sales_orders s JOIN sales_items si ON s.sale_id = si.sale_id WHERE s.year_filter = ? AND si.factory_source = ?", (year, user_factory)).fetchall()]
                purchases_list = [{"supplier": r[0], "summary": r[1], "cost": r[2], "date": r[3]} for r in cursor.execute("SELECT supplier_name, items_summary, total_cost_iqd, purchase_date FROM purchase_orders p JOIN purchase_items pi ON p.purchase_id = pi.purchase_id WHERE p.year_filter = ? AND pi.factory_destination = ?", (year, user_factory)).fetchall()]
            else:
                sales_list = [{"customer": r[0], "summary": r[1], "total": r[2], "date": r[3]} for r in cursor.execute("SELECT customer_name, items_summary, total_price_iqd, sale_date FROM sales_orders WHERE year_filter = ?", (year,)).fetchall()]
                purchases_list = [{"supplier": r[0], "summary": r[1], "cost": r[2], "date": r[3]} for r in cursor.execute("SELECT supplier_name, items_summary, total_cost_iqd, purchase_date FROM purchase_orders WHERE year_filter = ?", (year,)).fetchall()]
            
            # تقسيم الأداء حسب المصنع (مع التصفية)
            sales_split = {r[0]: r[1] for r in cursor.execute("SELECT factory_source, SUM(qty * price_per_unit) FROM sales_orders s JOIN sales_items si ON s.sale_id = si.sale_id WHERE s.year_filter = ? GROUP BY factory_source", (year,)).fetchall()}
            purchases_split = {r[0]: r[1] for r in cursor.execute("SELECT factory_destination, SUM(qty * price_per_unit) FROM purchase_orders p JOIN purchase_items pi ON p.purchase_id = pi.purchase_id WHERE p.year_filter = ? GROUP BY factory_destination", (year,)).fetchall()}
            exp_split = {r[0]: r[1] for r in cursor.execute("SELECT factory_allocation, SUM(amount) FROM expenses WHERE year_filter = ? GROUP BY factory_allocation", (year,)).fetchall()}
            
            # إذا كان المستخدم خاصاً بمصنع، نعيد بياناته فقط
            if user_factory != 'all':
                factory_perf = {
                    user_factory: {
                        "sales": sales_split.get(user_factory, 0), 
                        "purchases": purchases_split.get(user_factory, 0), 
                        "expenses": exp_split.get(user_factory, 0)
                    }
                }
            else:
                factory_perf = {
                    "nojoom": {"sales": sales_split.get('معمل النجوم', 0), "purchases": purchases_split.get('معمل النجوم', 0), "expenses": exp_split.get('معمل النجوم', 0)},
                    "mina": {"sales": sales_split.get('معمل مينا', 0), "purchases": purchases_split.get('معمل مينا', 0), "expenses": exp_split.get('معمل مينا', 0)},
                    "general": exp_split.get('عام / إدارة', 0)
                }
            
            return jsonify({"year": year, "total_sales": total_sales, "paid_sales": paid_sales, "total_purchases": total_purchases, "total_expenses": total_expenses, "sales_list": sales_list, "purchases_list": purchases_list, "factory_perf": factory_perf})
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route('/api/reports/professional_statement', methods=['POST'])
def get_professional_statement():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    party_type, party_name = data.get('party_type'), data.get('party_name')
    item_filter, factory_filter = data.get('item_filter', ''), data.get('factory_filter', '')
    date_from, date_to = data.get('date_from', '2000-01-01'), data.get('date_to', '2099-12-31')
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ledger, balance = [], 0.0
            if party_type == 'customer':
                q_sales = '''SELECT s.sale_date, s.sale_id, si.cup_size, si.qty, si.price_per_unit, si.factory_source 
                             FROM sales_orders s JOIN sales_items si ON s.sale_id = si.sale_id 
                             WHERE s.customer_name = ? AND s.sale_date BETWEEN ? AND ?'''
                params = [party_name, date_from, date_to]
                if item_filter: q_sales += " AND si.cup_size = ?"; params.append(item_filter)
                if factory_filter: q_sales += " AND si.factory_source = ?"; params.append(factory_filter)
                cursor.execute(q_sales, tuple(params))
                for r in cursor.fetchall():
                    desc = f"فاتورة مبيعات #{r[1]} - قياس {r[2]} (الكمية: {r[3]} كارتون × {r[4]:,} د.ع) [{r[5]}]"
                    total_debit = r[3] * r[4]
                    ledger.append({"date": r[0], "desc": desc, "debit": total_debit, "credit": 0})
                
                if not item_filter and not factory_filter:
                    cursor.execute("SELECT record_date, 'سند قبض نقدي (' || payment_method || ')', amount FROM customer_receipts WHERE customer_name = ? AND record_date BETWEEN ? AND ?", (party_name, date_from, date_to))
                    for r in cursor.fetchall(): ledger.append({"date": r[0], "desc": r[1], "debit": 0, "credit": r[2]})
                    cursor.execute("SELECT sale_date, 'دفعة مقدمة مع الفاتورة #' || sale_id, amount_paid_iqd FROM sales_orders WHERE customer_name = ? AND amount_paid_iqd > 0 AND sale_date BETWEEN ? AND ?", (party_name, date_from, date_to))
                    for r in cursor.fetchall(): ledger.append({"date": r[0], "desc": r[1], "debit": 0, "credit": r[2]})
                
                ledger.sort(key=lambda x: x['date'])
                for row in ledger: balance += (row['debit'] - row['credit']); row['balance'] = balance
            else:
                q_purchases = '''SELECT p.purchase_date, p.purchase_id, pi.material_name, pi.qty, pi.price_per_unit, pi.factory_destination 
                                 FROM purchase_orders p JOIN purchase_items pi ON p.purchase_id = pi.purchase_id 
                                 WHERE p.supplier_name = ? AND p.purchase_date BETWEEN ? AND ?'''
                params = [party_name, date_from, date_to]
                if item_filter: q_purchases += " AND pi.material_name = ?"; params.append(item_filter)
                if factory_filter: q_purchases += " AND pi.factory_destination = ?"; params.append(factory_filter)
                cursor.execute(q_purchases, tuple(params))
                for r in cursor.fetchall():
                    desc = f"فاتورة مشتريات #{r[1]} - {r[2]} (الكمية: {r[3]} × السعر: {r[4]:,}) [{r[5]}]"
                    total_credit = r[3] * r[4]
                    ledger.append({"date": r[0], "desc": desc, "debit": 0, "credit": total_credit})
                
                if not item_filter and not factory_filter:
                    cursor.execute("SELECT purchase_date, 'دفعة مسددة للفاتورة #' || purchase_id, amount_paid_iqd FROM purchase_orders WHERE supplier_name = ? AND amount_paid_iqd > 0 AND purchase_date BETWEEN ? AND ?", (party_name, date_from, date_to))
                    for r in cursor.fetchall(): ledger.append({"date": r[0], "desc": r[1], "debit": r[2], "credit": 0})
                
                ledger.sort(key=lambda x: x['date'])
                for row in ledger: balance += (row['credit'] - row['debit']); row['balance'] = balance
            return jsonify({"status": "success", "ledger": ledger, "final_balance": balance})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/accounts/customer/receipt', methods=['POST'])
def add_customer_receipt():
    data = request.json
    name, amount, method, deposit = data['customer_name'], float(data['amount']), data['method'], data['deposit']
    r_date = data.get('date') or datetime.now().strftime("%Y-%m-%d")
    year = int(r_date.split('-')[0])
    splits = data.get('splits')  # قائمة التقسيمات الجديدة
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # ---- طريقة التقسيم (الجديدة) ----
            if splits and len(splits) > 1:
                total_split = sum(float(s['amount']) for s in splits)
                if abs(total_split - amount) > 0.01:
                    return jsonify({"status": "error", "message": "مجموع التقسيمات لا يساوي المبلغ الإجمالي"}), 400
                
                cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
                current_bal = (cursor.fetchone() or [0.0])[0]
                new_bal = current_bal
                
                for split in splits:
                    split_amt = float(split['amount'])
                    split_factory = split['factory']
                    if split_amt <= 0: continue
                    
                    # سجل مقبوضات لكل معمل
                    cursor.execute("""INSERT INTO customer_receipts 
                        (customer_name, amount, payment_method, deposit_to, record_date, year_filter, factory_allocation) 
                        VALUES (?, ?, ?, ?, ?, ?, ?)""", 
                        (name, split_amt, method, deposit, r_date, year, split_factory))
                    
                    # حركة خزنة لكل معمل
                    new_bal += split_amt
                    cursor.execute("""INSERT INTO main_safe 
                        (type, amount, description, user_name, current_balance, destination, year_filter) 
                        VALUES ('In', ?, ?, 'سند مقبوضات (تقسيم)', ?, ?, ?)""", 
                        (split_amt, f"مقبوض من {name} - {split_factory}", new_bal, deposit, year))
                
                conn.commit()
                return jsonify({"status": "success", "message": "تم تسجيل المقبوضات بالتقسيم"})
            
            # ---- الطريقة القديمة (للمستخدمين الذين لا يختارون التقسيم) ----
            factory = data.get('factory', 'عام')
            cursor.execute("INSERT INTO customer_receipts (customer_name, amount, payment_method, deposit_to, record_date, year_filter, factory_allocation) VALUES (?, ?, ?, ?, ?, ?, ?)", (name, amount, method, deposit, r_date, year, factory))
            cursor.execute("SELECT current_balance FROM main_safe ORDER BY transaction_id DESC LIMIT 1")
            current_bal = (cursor.fetchone() or [0.0])[0]
            cursor.execute("INSERT INTO main_safe (type, amount, description, user_name, current_balance, destination, year_filter) VALUES ('In', ?, ?, 'سند مقبوضات', ?, ?, ?)", (amount, f"مقبوض من العميل {name} - معمل: {factory}", current_bal + amount, deposit, year))
            conn.commit()
            return jsonify({"status": "success"})
    except Exception as e: 
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/hr/employees/add', methods=['POST'])
def add_employee():
    if not verify_pass_header():
        return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    try:
        # التأكد من وجود الحقول المطلوبة
        required = ['name', 'job_title', 'daily_rate']
        for field in required:
            if field not in data or not data[field]:
                return jsonify({"status": "error", "message": f"الحقل {field} مطلوب"}), 400

        # معالجة الراتب: إزالة الفواصل وتحويلها إلى float
        daily_rate_str = data['daily_rate'].replace(',', '')
        try:
            daily_rate = float(daily_rate_str)
        except ValueError:
            return jsonify({"status": "error", "message": "الراتب يجب أن يكون رقماً"}), 400

        salary_type = data.get('salary_type', 'يومي')
        name = data['name'].strip()
        job_title = data['job_title'].strip()

        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO employees (name, job_title, daily_rate, salary_type) VALUES (?, ?, ?, ?)",
                (name, job_title, daily_rate, salary_type)
            )
            conn.commit()
            return jsonify({"status": "success", "message": "تمت إضافة الموظف بنجاح"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "اسم الموظف موجود مسبقاً، يرجى استخدام اسم آخر"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/hr/employees/get', methods=['GET'])
def get_employees():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    with get_db_connection() as conn:
        emps = [{"id": r[0], "name": r[1], "job_title": r[2], "daily_rate": r[3], "salary_type": r[4]} for r in conn.execute("SELECT emp_id, name, job_title, daily_rate, salary_type FROM employees ORDER BY name").fetchall()]
        return jsonify({"employees": emps})

@app.route('/api/hr/attendance/save', methods=['POST'])
def save_attendance():
    if not verify_pass_header(): return jsonify({"error": "غير مصرح لك"}), 401
    data = request.json
    record_date = data['date']
    month, year = record_date[:7], int(record_date[:4])
    try:
        with get_db_connection() as conn:
            for att in data['attendance_records']:
                emp_id, status = att['emp_id'], att['status'].upper() if att['status'] else ''
                ot_h, ot_m = float(att['ot_hours'] or 0), float(att['ot_manual'] or 0)
                adv = float(att['advance'] or 0)
                conn.execute("DELETE FROM attendance WHERE emp_id = ? AND record_date = ?", (emp_id, record_date))
                if status != '' or ot_h > 0 or ot_m > 0 or adv > 0: 
                    conn.execute("INSERT INTO attendance (emp_id, record_date, status_code, ot_hours, ot_manual_amount, advance_amount, month_filter, year_filter) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (emp_id, record_date, status, ot_h, ot_m, adv, month, year))
            conn.commit()
            return jsonify({"status": "success", "message": "تم حفظ الحضور اليومي 📝"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/hr/payroll/get', methods=['GET'])
def get_payroll():
    if not verify_pass_header():
        return jsonify({"error": "غير مصرح لك"}), 401
    month = request.args.get('month')
    try:
        year_int, month_int = map(int, month.split('-'))
        days_in_month = calendar.monthrange(year_int, month_int)[1]
    except:
        days_in_month = 30
        
    with get_db_connection() as conn:
        employees = conn.execute("SELECT emp_id, name, job_title, daily_rate, salary_type FROM employees").fetchall()
        payroll_data = []
        for emp in employees:
            emp_id, name, job, rate, salary_type = emp[0], emp[1], emp[2], emp[3], emp[4]
            records = conn.execute("SELECT status_code, ot_hours, ot_manual_amount, advance_amount FROM attendance WHERE emp_id = ? AND month_filter = ?", (emp_id, month)).fetchall()
            
            days_2 = days_v = days_l = days_x = days_1 = 0
            additions = deductions = advances = 0
            
            actual_daily = (rate / days_in_month) if salary_type == 'شهري' else rate
            expected_monthly = rate if salary_type == 'شهري' else (rate * days_in_month)
            
            for r in records:
                status, ot_h, ot_m, adv = r[0], r[1], r[2], r[3] if len(r) > 3 and r[3] else 0
                if status == '2':
                    days_2 += 1
                elif status == 'V':
                    days_v += 1
                elif status == 'L':
                    days_l += 1
                elif status == 'X':
                    days_x += 1
                elif status == '1':
                    days_1 += 1
                additions += (ot_h * (actual_daily / 8.0)) + ot_m
                advances += adv
            
            # ✅ المعادلة النهائية:
            # - الإجازة (L) لا تُحتسب ولا تُخصم (تم إلغاؤها)
            # - الغياب (X) لا يُحتسب ويُخصم يوم واحد
            net_days = days_2 + days_v + 0.5 * days_1 - days_x
            
            accrued = net_days * actual_daily + additions
            
            # الخصومات للعرض فقط (الغياب يوم واحد)
            deductions = days_x * actual_daily
            
            net_salary = accrued - advances
            
            payroll_data.append({
                "name": name,
                "job": job,
                "salary_type": salary_type,
                "actual_daily": actual_daily,
                "expected_monthly": expected_monthly,
                "days_2": days_2,
                "days_v": days_v,
                "days_l": days_l,
                "days_x": days_x,
                "days_1": days_1,
                "additions": additions,
                "deductions": deductions,
                "advances": advances,
                "net_salary": net_salary,
                "accrued": accrued
            })
        return jsonify({"payroll": payroll_data, "days_in_month": days_in_month})

# --- واجهة المستخدم ---
@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>نظام الإدارة الموحد - (النجوم & مينا)</title>
        <link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
        <style>
            :root {
                --bg-color: #f0f4f8; --card-bg: #ffffff; --primary-text: #1e293b; --secondary-text: #64748b; 
                --accent-blue: #2563eb; --success-green: #16a34a; --danger-red: #dc2626; --warning-orange: #ea580c; 
                --border-color: #cbd5e1; --radius: 16px; --font-family: 'Tajawal', sans-serif;
            }
            body { font-family: var(--font-family); background-color: var(--bg-color); color: var(--primary-text); margin: 0; display: flex; }
            .sidebar { width: 260px; background-color: #0f172a; color: white; min-height: 100vh; padding: 30px 0; display: none; box-shadow: 4px 0 15px rgba(0,0,0,0.1); }
            .sidebar h2 { text-align: center; font-size: 18px; margin-bottom: 40px; padding-bottom: 20px; border-bottom: 1px solid rgba(255,255,255,0.1); }
            .sidebar button { width: 100%; background: none; border: none; color: #cbd5e1; padding: 16px 25px; text-align: right; font-size: 16px; font-family: inherit; cursor: pointer; transition: 0.3s; border-right: 4px solid transparent; }
            .sidebar button:hover, .sidebar button.active { background-color: rgba(255,255,255,0.05); color: white; border-right-color: var(--success-green); font-weight: 700; }
            .content { flex: 1; padding: 40px; overflow-y: auto; display: none; }
            .login-screen { position: fixed; top:0; left:0; width:100%; height:100%; background: var(--bg-color); display:flex; justify-content:center; align-items:center; z-index:2000; }
            .login-card { background: var(--card-bg); padding: 50px 40px; border-radius: 24px; border: 1px solid var(--border-color); box-shadow: 0 10px 30px rgba(0,0,0,0.05); text-align: center; max-width: 400px; width: 90%; }
            .header-title { font-size: 26px; font-weight: 800; color: var(--primary-text); margin-top: 0; margin-bottom: 30px; text-align: right; border-bottom: 3px solid var(--accent-blue); padding-bottom: 10px; display: inline-block;}
            .card { background: var(--card-bg); padding: 30px; border-radius: var(--radius); box-shadow: 0 4px 15px rgba(0,0,0,0.02); border: 1px solid var(--border-color); margin-bottom: 25px; }
            .years-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 40px; }
            .year-card { background: var(--card-bg); border: 1px solid var(--border-color); padding: 35px 20px; border-radius: var(--radius); text-align: center; cursor: pointer; transition: transform 0.2s, box-shadow 0.2s; box-shadow: 0 4px 10px rgba(0,0,0,0.02); }
            .year-card:hover { transform: translateY(-4px); box-shadow: 0 10px 25px rgba(0,0,0,0.06); border-color: var(--accent-blue); }
            .year-card h2 { color: var(--primary-text); font-size: 28px; font-weight: 800; margin: 0 0 10px 0; }
            .card-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; margin-bottom: 35px; }
            .value { font-size: 26px; font-weight: 800; margin-top: 15px; }
            .page { display: none; animation: fadeIn 0.4s ease-in-out; } 
            .page.active { display: block; }
            @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
            table { width: 100%; border-collapse: separate; border-spacing: 0; margin-top: 15px; margin-bottom: 25px; }
            th, td { padding: 12px; border-bottom: 1px solid var(--border-color); text-align: right; font-size: 14px; }
            th { background-color: #f8fafc; color: var(--secondary-text); font-weight: 700; border-bottom: 2px solid var(--border-color); }
            .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; margin-bottom: 20px; }
            .form-group { text-align: right; display: flex; flex-direction: column; }
            label { margin-bottom: 8px; font-weight: 700; font-size: 14px; color: var(--secondary-text); }
            input, select { padding: 12px 15px; border: 1px solid var(--border-color); border-radius: 10px; font-size: 15px; font-family: inherit; background-color: #f8fafc; transition: border-color 0.2s; }
            input:focus, select:focus { outline: none; border-color: var(--accent-blue); background-color: #fff; }
            .item-row { display: flex; flex-wrap: wrap; gap: 15px; background: #f8fafc; padding: 15px; border-radius: 12px; margin-bottom: 15px; align-items: flex-end; border: 1px solid var(--border-color); }
            .item-row .form-group { flex: 1; min-width: 130px; }
            .btn { background-color: var(--success-green); color: white; border: none; padding: 14px; border-radius: 10px; cursor: pointer; font-size: 16px; font-family: inherit; font-weight: 800; width: 100%; transition: background-color 0.2s, transform 0.1s; }
            .btn:hover { background-color: #15803d; transform: translateY(-1px); }
            .btn-plus { background-color: var(--accent-blue); color: white; border: none; padding: 12px 20px; border-radius: 10px; cursor: pointer; font-weight: 700; font-size: 14px; margin-bottom: 15px; transition: 0.2s; font-family: inherit;}
            .btn-del { background-color: #fef2f2; color: var(--danger-red); border: 1px solid #fecaca; padding: 12px; border-radius: 10px; cursor: pointer; font-weight: 700; transition: 0.2s; font-family: inherit;}
            h3, h4 { color: var(--primary-text); margin-top: 0; font-weight: 800; }
            .badge-nojoom { background: #eff6ff; color: #1d4ed8; padding: 4px 8px; border-radius: 6px; font-size: 13px; font-weight: bold; border: 1px solid #bfdbfe; }
            .badge-mina { background: #faf5ff; color: #7e22ce; padding: 4px 8px; border-radius: 6px; font-size: 13px; font-weight: bold; border: 1px solid #e9d5ff; }
            .dot { height: 14px; width: 14px; background-color: #bbb; border-radius: 50%; display: inline-block; margin-left: 5px; vertical-align: middle;}
            .dot.red { background-color: var(--danger-red); box-shadow: 0 0 5px var(--danger-red);}
            .dot.orange { background-color: var(--warning-orange); }
            .dot.green { background-color: var(--success-green); }
            
            /* تنسيق حقول الأرقام الحية */
            .num-input { direction: ltr; text-align: left; font-family: 'Arial', sans-serif; }
            
            /* تنسيق خاص لشاشة اختيار المعمل المركزية */
            #hub-container { background: #f8fafc; flex-direction: column; }
            .hub-card { border: 2px solid transparent; background: #fff; padding: 40px 20px; border-radius: 20px; text-align: center; cursor: pointer; transition: 0.3s; box-shadow: 0 10px 25px rgba(0,0,0,0.05); }
            .hub-card:hover { transform: translateY(-10px); box-shadow: 0 15px 35px rgba(0,0,0,0.1); }
        </style>
    </head>
    <body>

        <div class="login-screen" id="login-container">
            <div class="login-card">
                <h2 style="color:var(--primary-text); margin-top:0; font-size:24px; font-weight:800;">الكيان المالي الموحد</h2>
                <p style="color:var(--secondary-text); font-size:15px; margin-bottom:30px;">(معمل النجوم & معمل مينا)</p>
                <input type="password" id="sys-pass-input" placeholder="أدخل الرقم السري هنا" style="width:85%; text-align:center; font-size:18px; margin-bottom:25px; border-radius:12px;">
                <button class="btn" onclick="attemptLogin()">دخول آمن للنظام 🔐</button>
                <p id="login-err" style="color:var(--danger-red); font-size:14px; margin-top:15px; display:none; font-weight:700;"></p>
            </div>
        </div>

        <div class="login-screen" id="hub-container" style="display:none; z-index:1500;">
            <div style="text-align:center; max-width: 900px; width: 90%;">
                <h1 class="header-title" style="border:none; font-size:32px; margin-bottom:10px;">أهلاً بك، اختر مساحة العمل</h1>
                <p style="color:var(--secondary-text); font-size:18px; margin-bottom:40px;">الرجاء تحديد المعمل أو الكيان المالي الذي ترغب بإدارته الآن</p>
                
                <div class="card-grid" style="grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 30px;">
                    <div class="hub-card" style="border-color: #bfdbfe; background: #eff6ff;" onclick="selectWorkspace('معمل النجوم')">
                        <div style="font-size: 55px; margin-bottom:15px;">✨</div>
                        <h2 style="color: #1d4ed8; margin-bottom:5px;">معمل النجوم</h2>
                        <p style="color:#3b82f6; font-weight:bold; margin-top:0;">إدارة وحسابات منفصلة</p>
                    </div>
                    <div class="hub-card" style="border-color: #e9d5ff; background: #faf5ff;" onclick="selectWorkspace('معمل مينا')">
                        <div style="font-size: 55px; margin-bottom:15px;">🏭</div>
                        <h2 style="color: #7e22ce; margin-bottom:5px;">معمل مينا</h2>
                        <p style="color:#a855f7; font-weight:bold; margin-top:0;">إدارة وحسابات منفصلة</p>
                    </div>
                    <div class="hub-card" style="border-color: var(--success-green); background: #f0fdf4;" onclick="selectWorkspace('all')">
                        <div style="font-size: 55px; margin-bottom:15px;">📊</div>
                        <h2 style="color: var(--success-green); margin-bottom:5px;">المشتركة</h2>
                        <p style="color:#22c55e; font-weight:bold; margin-top:0;">إدارة الكيان الموحد معاً</p>
                    </div>
                </div>
                
                <button class="btn" style="background:#64748b; margin-top:40px; width:auto; padding: 12px 30px;" onclick="logoutSystem()">خروج من النظام 🔒</button>
            </div>
        </div>

        <div class="sidebar" id="main-sidebar">
            <h2 id="sidebar-title" style="color:#60a5fa;">مجموعة النجوم ومينا</h2>
            <button onclick="showHub()" style="background: rgba(255,255,255,0.1); border-radius: 8px; margin: 0 15px 20px 15px; width: calc(100% - 30px); color:#fff; font-weight:bold;">🔄 تبديل المعمل (Hub)</button>
            <button onclick="showPage('dashboard')" id="btn-dashboard" class="manager-only active">📊 الأرشيف والتقارير</button>
            <button onclick="showPage('expenses_page')" id="btn-expenses_page" style="color: #fca5a5;">💸 المصاريف والتشغيل</button>
            <button onclick="showPage('statement_page')" id="btn-statement_page" class="manager-only">🗂️ كشف حساب مركزي</button>
            <button onclick="showPage('production_panel')" id="btn-production_panel">🏭 الإنتاج</button>
            <button onclick="showPage('bom_calculator')" id="btn-bom_calculator" class="manager-only">🧮 حاسبة الكلف العامة</button>
            <button onclick="showPage('sales')" id="btn-sales">📦 المبيعات والفواتير</button>
            <button onclick="showPage('purchases')" id="btn-purchases">🛒 المشتريات (خامات)</button>
            <button onclick="showPage('accounts_page')" id="btn-accounts_page" class="manager-only">👥 سندات وحسابات</button>
            <button onclick="showPage('hr_page')" id="btn-hr_page" style="color: #fbbf24;">👥 الرواتب والموارد (محدث)</button>
            <button onclick="showPage('inventory')" id="btn-inventory">🏬 جرد وقوائم المخازن</button>
            <button onclick="showPage('users_page')" id="btn-users_page" class="admin-only manager-only" style="color:#fbbf24; display:none;">⚙️ إدارة الصلاحيات</button>
            <button onclick="logoutSystem()" style="color:#94a3b8; margin-top:40px;">🔒 تسجيل الخروج</button>
        </div>
        
        <div class="content" id="main-content">
            
            <div id="dashboard" class="page active">
                <h1 class="header-title">نظرة عامة والمركز المالي</h1>
                <div class="years-grid">
                    <div class="year-card" onclick="loadSelectedYearData(2025)"><h2>2025</h2><p>الأرشيف السنوي</p></div>
                    <div class="year-card" style="border-color: var(--success-green); box-shadow: 0 4px 15px rgba(22, 163, 74, 0.1);" onclick="loadSelectedYearData(2026)">
                        <h2 style="color: var(--success-green);">2026</h2><p>السنة الحالية</p>
                    </div>
                </div>
                
                <div id="annual-report-section" class="card" style="display:none;">
                    <h2 id="annual-title" style="margin-bottom: 25px; border-bottom: 1px solid var(--border-color); padding-bottom: 15px;">التقرير المالي للسنة</h2>
                    <div id="combined-dash" class="card-grid">
                        <div class="card" style="box-shadow:none; border: 1px solid #bbf7d0; background: #f0fdf4;">
                            <h4 style="color:#166534;">إجمالي المبيعات</h4>
                            <div id="y-sales" class="value num-input" style="color:#15803d; border:none; background:transparent;" readonly>0 د.ع</div>
                        </div>
                        <div class="card" style="box-shadow:none; border: 1px solid #fecaca; background: #fef2f2;">
                            <h4 style="color:#991b1b;">إجمالي المشتريات</h4>
                            <div id="y-purchases" class="value num-input" style="color:#b91c1c; border:none; background:transparent;" readonly>0 د.ع</div>
                        </div>
                        <div class="card" style="box-shadow:none; border: 1px solid #fde047; background: #fefce8;">
                            <h4 style="color:#854d0e;">إجمالي المصاريف التشغيلية</h4>
                            <div id="y-expenses" class="value num-input" style="color:#a16207; border:none; background:transparent;" readonly>0 د.ع</div>
                        </div>
                    </div>
                    
                    <h3 id="split-dash-title" style="margin-top:30px; border-bottom: 2px solid var(--accent-blue); padding-bottom:10px; display:inline-block;">أداء المعامل المنفصل (تحليلي):</h3>
                    <div id="split-dash" class="card-grid" style="margin-top:20px;">
                        <div id="card-nojoom" class="card" style="box-shadow:none; border: 2px solid #bfdbfe; background: #eff6ff;">
                            <h4 style="color:#1d4ed8; text-align:center; border-bottom:1px solid #bfdbfe; padding-bottom:10px;">✨ معمل النجوم ✨</h4>
                            <div style="display:flex; justify-content:space-between; margin-top:15px; font-weight:bold;">
                                <span>المبيعات:</span><span id="perf-n-sales" class="num-input" style="color:#15803d; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:10px; font-weight:bold;">
                                <span>مشتريات خامات:</span><span id="perf-n-purch" class="num-input" style="color:#b91c1c; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:10px; font-weight:bold;">
                                <span>المصاريف والتشغيل:</span><span id="perf-n-exp" class="num-input" style="color:#ea580c; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:15px; font-weight:900; border-top:2px solid #cbd5e1; padding-top:10px; font-size:18px;">
                                <span>الربح التقريبي:</span><span id="perf-n-net" class="num-input" style="color:#2563eb; background:transparent; border:none;">0 د.ع</span>
                            </div>
                        </div>
                        <div id="card-mina" class="card" style="box-shadow:none; border: 2px solid #e9d5ff; background: #faf5ff;">
                            <h4 style="color:#7e22ce; text-align:center; border-bottom:1px solid #e9d5ff; padding-bottom:10px;">🏭 معمل مينا 🏭</h4>
                            <div style="display:flex; justify-content:space-between; margin-top:15px; font-weight:bold;">
                                <span>المبيعات:</span><span id="perf-m-sales" class="num-input" style="color:#15803d; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:10px; font-weight:bold;">
                                <span>مشتريات خامات:</span><span id="perf-m-purch" class="num-input" style="color:#b91c1c; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:10px; font-weight:bold;">
                                <span>المصاريف والتشغيل:</span><span id="perf-m-exp" class="num-input" style="color:#ea580c; background:transparent; border:none;">0 د.ع</span>
                            </div>
                            <div style="display:flex; justify-content:space-between; margin-top:15px; font-weight:900; border-top:2px solid #cbd5e1; padding-top:10px; font-size:18px;">
                                <span>الربح التقريبي:</span><span id="perf-m-net" class="num-input" style="color:#7e22ce; background:transparent; border:none;">0 د.ع</span>
                            </div>
                        </div>
                    </div>

                    <h3 style="margin-top:30px;">📋 سجل الفواتير للعملاء:</h3>
                    <table><thead><tr><th>العميل</th><th>محتوى الفاتورة المُجمّع</th><th>المبلغ الكلي</th><th>التاريخ</th></tr></thead><tbody id="y-sales-table"></tbody></table>
                </div>
            </div>

            <div id="users_page" class="page">
                <h1 class="header-title">إدارة المستخدمين والصلاحيات</h1>
                <div class="card btn-add" style="border-top-color: var(--accent-blue);">
                    <h3>➕ إضافة مستخدم جديد</h3>
                    <div class="form-grid">
                        <div class="form-group"><label>اسم المستخدم:</label><input type="text" id="u-name" placeholder="الاسم هنا"></div>
                        <div class="form-group"><label>الرمز السري:</label><input type="text" id="u-pass" placeholder="الرقم السري"></div>
                        <div class="form-group"><label>الصلاحية:</label><select id="u-role"><option value="إداري">إداري (مقيد الحذف والتعديل)</option><option value="مدير">مدير (صلاحية كاملة)</option></select></div>
                        <div class="form-group"><button class="btn" style="margin-top:28px;" onclick="saveSystemUser()">حفظ المستخدم 💾</button></div>
                    </div>
                </div>
                <div class="card" style="border-top-color: var(--warning-orange);">
                    <h3>📋 قائمة المستخدمين المسجلين في النظام</h3>
                    <div style="overflow-x:auto;">
                        <table style="width:100%; text-align:right;">
                            <thead><tr><th>اسم المستخدم</th><th>الرمز السري</th><th>الصلاحية الممنوحة</th><th>إجراء</th></tr></thead>
                            <tbody id="users-tbody"><tr><td colspan="4" style="text-align:center;">جاري التحميل...</td></tr></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <div id="expenses_page" class="page">
                <h1 class="header-title">تسجيل المصاريف التشغيلية</h1>
                <div class="card" style="border-top-color: var(--danger-red);">
                    <div class="form-grid">
                        <div class="form-group"><label>تاريخ الصرف:</label><input type="date" id="exp-date" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>تبويب المصروف:</label><select id="exp-category" style="font-weight:bold;">
                            <option value="صيانة ومكائن">صيانة أجهزة ومكائن</option>
                            <option value="محروقات ووقود">محروقات ووقود (گاز/بانزين)</option>
                            <option value="رواتب وأجور">رواتب وأجور عاملين</option>
                            <option value="ضيافة ومطبخ">ضيافة ومستلزمات مطبخ</option>
                            <option value="إيجار">إيجار أو عقار</option>
                            <option value="قرطاسية ومكتبية">قرطاسية ومكتبية</option>
                            <option value="نقل وتحميل">نقل وتحميل</option>
                            <option value="نثرية أخرى">نثرية أخرى متنوعة</option>
                        </select></div>
                        <div class="form-group" id="container-exp-factory"><label>يتبع لمعمل / جهة:</label><select id="exp-factory" style="font-weight:bold; color:var(--accent-blue);">
                            <option value="معمل النجوم">معمل النجوم</option>
                            <option value="معمل مينا">معمل مينا</option>
                            <option value="عام / إدارة">مصروف عام / الإدارة المركزية</option>
                        </select></div>
                    </div>
                    <div class="form-grid" style="margin-top: 15px;">
                        <div class="form-group"><label>المبلغ المدفوع (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="exp-amount" value="0" style="color:var(--danger-red); font-weight:bold; font-size:18px;"></div>
                        <div class="form-group"><label>يُسحب من الخزنة:</label><select id="exp-wallet"></select></div>
                        <div class="form-group" style="flex:2;"><label>البيان والتفاصيل (مهم):</label><input type="text" id="exp-desc" placeholder="اكتب تفاصيل المصروف بدقة هنا..."></div>
                    </div>
                    <button class="btn btn-add" style="margin-top: 25px; background-color: var(--danger-red);" onclick="submitExpense()">تسجيل المصروف وخصم الرصيد 💸</button>
                </div>

                <div class="card" style="border-top-color: var(--warning-orange);">
                    <h3>🔍 سجل المصاريف السابقة</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>من تاريخ:</label><input type="date" id="list-exp-from" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>إلى تاريخ:</label><input type="date" id="list-exp-to" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><button class="btn" style="background:var(--warning-orange);" onclick="loadExpenses()">جلب السجلات</button></div>
                    </div>
                    <div style="overflow-x:auto; margin-top:20px;">
                        <table>
                            <thead><tr><th>التاريخ</th><th>التبويب</th><th>يتبع لـ</th><th>البيان</th><th>المبلغ</th><th>الخزنة</th><th>إجراء</th></tr></thead>
                            <tbody id="expenses-body"><tr><td colspan="7" style="text-align:center;">حدد التاريخ واضغط جلب السجلات</td></tr></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <div id="statement_page" class="page">
                <h1 class="header-title">كشف حساب مالي</h1>
                <div class="card" style="border-top-color: var(--accent-blue);">
                    <div class="form-grid">
                        <div class="form-group"><label>نوع الجهة:</label><select id="stmt-type" onchange="loadStatementContacts()"><option value="customer">عميل (مبيعات ومقبوضات)</option><option value="supplier">مورد (مشتريات ومدفوعات)</option></select></div>
                        <div class="form-group"><label>اسم الجهة:</label><select id="stmt-name"></select></div>
                        <div class="form-group"><label>حسب المادة (اختياري):</label><input type="text" id="stmt-filter" placeholder="مثال: 4oz أو ورق..."></div>
                        <div class="form-group" id="container-stmt-factory"><label>حسب المعمل (اختياري):</label><select id="stmt-factory"><option value="">-- كل المعامل --</option><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                    </div>
                    <div class="form-grid" style="margin-top:15px;">
                        <div class="form-group"><label>من تاريخ:</label><input type="date" id="stmt-from" lang="en-US"></div>
                        <div class="form-group"><label>إلى تاريخ:</label><input type="date" id="stmt-to" class="auto-date" lang="en-US"></div>
                        <div class="form-group" style="justify-content: flex-end;"><button class="btn" style="background:var(--accent-blue);" onclick="generateStatement()">عرض الكشف 📊</button></div>
                    </div>
                </div>
                <div class="card" id="stmt-result-card" style="display:none;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; border-bottom:2px solid var(--border-color); padding-bottom:15px;">
                        <h3 id="stmt-title" style="margin:0;">كشف حساب</h3>
                        <div style="font-size:20px; font-weight:bold;">الرصيد النهائي: <span id="stmt-final-balance" class="num-input" style="background:transparent; border:none;" dir="ltr">0</span> د.ع</div>
                    </div>
                    <div style="overflow-x:auto;">
                        <table class="statement-table">
                            <thead><tr><th>التاريخ</th><th>البيان (تفاصيل الكميات والمبالغ)</th><th>مدين (عَليّه)</th><th>دائن (لَه)</th><th>الرصيد التراكمي</th></tr></thead>
                            <tbody id="stmt-body"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <div id="sales" class="page">
                <h1 class="header-title">إصدار فاتورة مبيعات</h1>
                <div class="card">
                    <div class="form-grid">
                        <div class="form-group"><label>تاريخ الفاتورة:</label><input type="date" id="s-date" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>العميل المستفيد:</label><select id="s-customer"></select></div>
                        <div class="form-group"><label>السائق:</label><input type="text" id="s-driver" value="حيدر البصري"></div>
                        <div class="form-group"><label>رقم المركبة:</label><input type="text" id="s-car-no" value="54220 بصرة / حمل"></div>
                    </div>
                    
                    <h3 style="margin-top:30px; margin-bottom: 15px;">🛒 محتويات الفاتورة التفصيلية:</h3>
                    <div id="sales-items-container"></div>
                    <button class="btn-plus btn-add" onclick="addSalesItemRow()">إضافة مادة +</button>
                    
                    <div class="form-grid" style="margin-top:25px; background:#f8fafc; padding:20px; border-radius:12px; border: 1px solid var(--border-color);">
                        <div class="form-group"><label>الإجمالي الكلي (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="s-total-all" readonly style="font-weight:bold; font-size:18px; color:var(--primary-text); background:#e2e8f0;"></div>
                        <div class="form-group"><label>الدفعة النقدية المستلمة (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="s-paid-all" value="0" style="font-weight:bold; font-size:18px; color:var(--success-green);"></div>
                    </div>
                    <div style="display:flex; gap:15px; margin-top:20px;">
                        <button class="btn btn-add" style="flex:1;" onclick="submitSalesMulti(false)">حفظ الفاتورة فقط</button>
                        <button class="btn btn-add" style="flex:1; background-color: var(--accent-blue);" onclick="submitSalesMulti(true)">حفظ وطباعة 🖨️</button>
                    </div>
                </div>
                
                <div id="edit-sales-section" class="card" style="border-top-color: var(--warning-orange); margin-top:20px;">
    <h3>✏️ عرض وتعديل فواتير المبيعات السابقة</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>من تاريخ:</label><input type="date" id="edit-sales-from" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>إلى تاريخ:</label><input type="date" id="edit-sales-to" class="auto-date" lang="en-US"></div>
                        <div class="form-group" id="container-edit-sales-factory"><label>المعمل (اختياري):</label><select id="edit-sales-factory"><option value="">-- كل المعامل --</option><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                        <div class="form-group"><label>العميل (اختياري):</label><select id="edit-sales-customer"><option value="">-- كل العملاء --</option></select></div>
                        <div class="form-group"><button class="btn" style="background:var(--warning-orange);" onclick="loadSalesForEdit()">جلب الفواتير 🔍</button></div>
                    </div>
                    <div style="overflow-x:auto; margin-top:20px;">
                        <table>
                            <thead><tr><th>#</th><th>التاريخ</th><th>العميل</th><th>المحتويات</th><th>الإجمالي</th><th>المدفوع (سريع)</th><th>إجراء</th></tr></thead>
                            <tbody id="edit-sales-body"><tr><td colspan="7" style="text-align:center;">حدد نطاق التاريخ واضغط جلب الفواتير</td></tr></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <div id="purchases" class="page">
                <h1 class="header-title">تسجيل فاتورة مشتريات (خامات / قطع غيار)</h1>
                <div class="card">
                    <div class="form-grid" style="background:#fffbeb; padding:15px; border-radius:10px; border:1px solid #fde68a;">
                        <div class="form-group"><label>تصنيف المشتريات (مهم):</label><select id="p-category" style="font-weight:bold; color:var(--danger-red);"><option value="خامات">مشتريات خامات ومواد أولية</option><option value="قطع غيار">مشتريات قطع غيار ومعدات</option></select></div>
                        <div class="form-group"><label>عملة الفاتورة:</label><select id="p-currency" onchange="calculatePurchasesTotal()"><option value="IQD">دينار عراقي (د.ع)</option><option value="USD">دولار أمريكي ($)</option></select></div>
                        <div class="form-group"><label>سعر صرف الدولار:</label><input type="text" inputmode="numeric" class="num-input" id="p-exch-rate" value="1,500" oninput="calculatePurchasesTotal()"></div>
                    </div>

                    <div class="form-grid" style="margin-top:20px;">
                        <div class="form-group"><label>تاريخ الشراء:</label><input type="date" id="p-date" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>المورد / الشركة:</label><select id="p-supplier"></select></div>
                        <div class="form-group"><label>تُدفع من الخزنة:</label><select id="p-wallet"></select></div>
                    </div>
                    
                    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-top:30px; margin-bottom: 15px;">
                        <h3 style="margin:0;">🛒 المواد المشتراة وتوزيعها:</h3>
                        <button class="btn-del btn-add" style="margin:0; background:#f1f5f9; color:var(--primary-text); border-color:var(--border-color);" onclick="toggleExtraFees()">إضافة مصاريف شحن ونقل 🚛</button>
                    </div>

                    <div id="extra-fees-section" class="form-grid" style="display:none; background:#e0f2fe; padding:15px; border-radius:10px; margin-bottom:15px; border:1px solid #bae6fd;">
                        <div class="form-group"><label>أجور الشحن:</label><input type="text" inputmode="numeric" class="num-input p-fee" id="p-fee-shipping" value="0" oninput="calculatePurchasesTotal()"></div>
                        <div class="form-group"><label>تخليص كمركي:</label><input type="text" inputmode="numeric" class="num-input p-fee" id="p-fee-customs" value="0" oninput="calculatePurchasesTotal()"></div>
                        <div class="form-group"><label>نقل داخلي:</label><input type="text" inputmode="numeric" class="num-input p-fee" id="p-fee-transport" value="0" oninput="calculatePurchasesTotal()"></div>
                        <div class="form-group"><label>أجور تنزيل:</label><input type="text" inputmode="numeric" class="num-input p-fee" id="p-fee-unloading" value="0" oninput="calculatePurchasesTotal()"></div>
                    </div>

                    <div id="purchases-items-container"></div>
                    <button class="btn-plus btn-add" onclick="addPurchasesItemRow()">إضافة مادة أخرى +</button>
                    
                    <div class="form-grid" style="margin-top:25px; background:#f8fafc; padding:20px; border-radius:12px; border: 1px solid var(--border-color);">
    <div class="form-group"><label>الإجمالي الكلي (بالعملة المحددة):</label><input type="text" inputmode="numeric" class="num-input" id="p-total-raw" readonly style="font-weight:bold; font-size:18px; background:#e2e8f0;"></div>
    <div class="form-group"><label>المدفوع من الخزنة بالعملة المحددة:</label><input type="text" inputmode="numeric" class="num-input" id="p-paid-raw" value="0" style="font-weight:bold; font-size:18px; color:var(--danger-red);" oninput="updatePurchaseSplitTotals()"></div>
</div>

<!-- حقل التقسيم للدفع (جديد) -->
<div id="purchase-split-section" style="display:none; background:#fef2f2; padding:15px; border-radius:10px; border:1px solid #fecaca; margin-top:10px;">
    <div style="display:flex; gap:20px; flex-wrap:wrap; align-items:flex-end;">
        <div class="form-group" style="flex:1;"><label style="color:#1d4ed8;">الدفع لـ معمل النجوم:</label><input type="text" inputmode="numeric" class="num-input" id="p-split-n" value="0" oninput="validatePurchaseSplit()"></div>
        <div class="form-group" style="flex:1;"><label style="color:#7e22ce;">الدفع لـ معمل مينا:</label><input type="text" inputmode="numeric" class="num-input" id="p-split-m" value="0" oninput="validatePurchaseSplit()"></div>
        <div class="form-group" style="flex:0.5;"><button class="btn" style="background:#475569; padding:10px 20px;" onclick="togglePurchaseSplit()">🔀 تقسيم الدفعة</button></div>
    </div>
    <p id="p-split-msg" style="color:var(--danger-red); font-weight:bold; margin-top:10px;"></p>
</div>
                    <div style="display:flex; gap:15px; margin-top:20px;">
                        <button class="btn btn-add" style="flex:1;" onclick="submitPurchasesMulti(false)">حفظ فاتورة المشتريات فقط</button>
                        <button class="btn btn-add" style="flex:1; background-color: var(--accent-blue);" onclick="submitPurchasesMulti(true)">حفظ وطباعة 🖨️</button>
                    </div>
                </div>
                
                <div class="card" style="border-top-color: var(--warning-orange); margin-top:20px;">
                    <h3>✏️ عرض وتعديل فواتير المشتريات السابقة</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>من تاريخ:</label><input type="date" id="edit-purch-from" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>إلى تاريخ:</label><input type="date" id="edit-purch-to" class="auto-date" lang="en-US"></div>
                        <div class="form-group" id="container-edit-purch-factory"><label>المعمل (اختياري):</label><select id="edit-purch-factory"><option value="">-- كل المعامل --</option><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                        <div class="form-group"><label>المورد (اختياري):</label><select id="edit-purch-supplier"><option value="">-- كل الموردين --</option></select></div>
                        <div class="form-group"><button class="btn" style="background:var(--warning-orange);" onclick="loadPurchasesForEdit()">جلب الفواتير 🔍</button></div>
                    </div>
                    <div style="overflow-x:auto; margin-top:20px;">
                        <table>
                            <thead><tr><th>#</th><th>التاريخ</th><th>المورد</th><th>المحتويات</th><th>الإجمالي</th><th>الخزنة</th><th>المدفوع (سريع)</th><th>إجراء</th></tr></thead>
                            <tbody id="edit-purch-body"><tr><td colspan="8" style="text-align:center;">حدد نطاق التاريخ واضغط جلب الفواتير</td></tr></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <div id="accounts_page" class="page">
                <h1 class="header-title">إدارة جهات التعامل والخزنات</h1>
                
                <div class="card" style="border-top-color: var(--accent-blue); background:#eff6ff;">
                    <h3 style="margin-top:0; color:var(--accent-blue);">🔄 تحويل أرصدة بين الخزنات</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>تاريخ التحويل:</label><input type="date" id="trans-date" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>من خزنة (سحب الرصيد):</label><select id="trans-from"></select></div>
                        <div class="form-group"><label>إلى خزنة (إيداع الرصيد):</label><select id="trans-to"></select></div>
                        <div class="form-group"><label>المبلغ المحول (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="trans-amount" value="0" style="font-weight:bold; color:var(--danger-red);"></div>
                        <div class="form-group" style="flex:2;"><label>البيان / ملاحظة:</label><input type="text" id="trans-note" placeholder="سبب التحويل..."></div>
                    </div>
                    <button class="btn btn-add" style="margin-top:15px; background:var(--accent-blue);" onclick="transferBalance()">تنفيذ التحويل 💸</button>
                </div>

                <div class="card" style="border-top-color: var(--success-green); background:#f0fdf4;">
                    <h3 style="margin-top:0;">🏦 إضافة خزنة أو منفذ جديد</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>اسم الخزنة / المنفذ الجديد:</label><input type="text" id="new-wallet-name" placeholder="مثال: منفذ الشمال..."></div>
                        <div class="form-group"><button class="btn btn-add" onclick="addNewWallet()">إضافة المنفذ للقائمة ➕</button></div>
                    </div>
                </div>

                <div class="card">
                    <h3>➕ إضافة وتعديل العملاء والموردين</h3>
                    <div class="form-grid">
                        <div class="form-group"><label>نوع الجهة:</label><select id="contact-type"><option value="customer">عميل</option><option value="supplier">مورد</option></select></div>
                        <div class="form-group"><label>الاسم:</label><input type="text" id="contact-name" placeholder="الاسم الكامل"><input type="hidden" id="contact-id"></div>
                        <div class="form-group"><label>رقم الهاتف:</label><input type="text" id="contact-phone" placeholder="مثال: 0780000000" class="num-input"></div>
                        <div class="form-group"><label>المدينة / العنوان:</label><input type="text" id="contact-city" placeholder="مثال: البصرة - الزبير"></div>
                        <div class="form-group" style="display:flex; flex-direction:row; gap:10px; align-items:flex-end;">
                            <button class="btn btn-add" style="flex:1;" onclick="saveContact('add')">إضافة ➕</button>
                            <button class="btn btn-edit" style="background:var(--accent-blue); flex:1;" onclick="saveContact('edit')">تعديل ✏️</button>
                        </div>
                    </div>
                    <div class="form-grid" style="margin-top: 20px; background:#f8fafc; padding:20px; border-radius:12px; border: 1px solid var(--border-color);">
                        <div class="form-group"><label>لتعديل عميل مسجل:</label><select id="edit-customer-list" onchange="loadContactForEdit(this, 'customer')"></select></div>
                        <div class="form-group"><label>لتعديل مورد مسجل:</label><select id="edit-supplier-list" onchange="loadContactForEdit(this, 'supplier')"></select></div>
                    </div>
                </div>
                <div class="card">
    <h3>💵 سند مقبوضات نقدي من عميل</h3>
    <div class="form-grid">
        <div class="form-group"><label>تاريخ السند:</label><input type="date" id="rec-date" class="auto-date" lang="en-US"></div>
        <div class="form-group" id="container-rec-factory"><label>تخصيص السند لمعمل:</label>
            <select id="rec-factory" onchange="toggleReceiptSplit()">
                <option value="عام">عام / بدون تخصيص</option>
                <option value="معمل النجوم">معمل النجوم</option>
                <option value="معمل مينا">معمل مينا</option>
                <option value="SPLIT">🔀 تقسيم بين المعاملين</option>
            </select>
        </div>
        <div class="form-group"><label>اسم العميل:</label><select id="rec-customer"></select></div>
        <div class="form-group"><label>المبلغ الإجمالي (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="rec-amount" value="0" oninput="updateSplitTotals()"></div>
        <div class="form-group"><label>طريقة الدفع:</label><input type="text" id="rec-method" value="نقدي"></div>
        <div class="form-group"><label>إيداع في:</label><select id="rec-deposit"></select></div>
    </div>
    
    <!-- حقل التقسيم الجديد (يظهر عند اختيار SPLIT) -->
    <div id="receipt-split-section" style="display:none; background:#f0fdf4; padding:15px; border-radius:10px; border:1px solid #bbf7d0; margin-top:15px;">
        <div style="display:flex; gap:20px; flex-wrap:wrap;">
            <div class="form-group" style="flex:1;"><label style="color:#1d4ed8;">المبلغ لـ معمل النجوم:</label><input type="text" inputmode="numeric" class="num-input" id="rec-split-n" value="0" oninput="validateSplitReceipt()"></div>
            <div class="form-group" style="flex:1;"><label style="color:#7e22ce;">المبلغ لـ معمل مينا:</label><input type="text" inputmode="numeric" class="num-input" id="rec-split-m" value="0" oninput="validateSplitReceipt()"></div>
        </div>
        <p id="rec-split-msg" style="color:var(--danger-red); font-weight:bold; margin-top:10px;"></p>
    </div>

    <button class="btn btn-add" style="margin-top:15px; background:var(--accent-blue);" onclick="submitReceipt()">حفظ السند المالي 📑</button>
</div>
            </div>
            
            <div id="hr_page" class="page">
                <h1 class="header-title">إدارة الموارد البشرية والرواتب</h1>
                <div class="card btn-add">
                    <h3>➕ إضافة موظف / عامل جديد</h3>
                    <div class="form-grid">
                        <div class="form-group"><label>الاسم الكامل:</label><input type="text" id="hr-emp-name"></div>
                        <div class="form-group"><label>الوظيفة:</label><select id="hr-emp-job"><option>مشغل مكينة</option><option>فني صيانة</option><option>عامل تعبئة</option><option>إداري</option><option>سائق</option></select></div>
                        <div class="form-group"><label>نظام الراتب:</label><select id="hr-emp-salary-type"><option value="يومي">يومي (أجر باليوم)</option><option value="شهري">شهري (راتب ثابت)</option></select></div>
                        <div class="form-group"><label>مقدار الراتب (د.ع):</label><input type="text" inputmode="numeric" class="num-input" id="hr-emp-rate" value="15,000"></div>
                        <div class="form-group"><button class="btn" style="margin-top:28px;" onclick="addEmployee()">إضافة الموظف</button></div>
                    </div>
                </div>
                <div class="card" style="border-top-color: var(--accent-blue);">
                    <h3>📝 تسجيل الحضور والانصراف اليومي (مع السلف)</h3>
                    <div class="form-group" style="width:200px; margin-bottom:15px;"><label>تاريخ التسجيل:</label><input type="date" id="hr-att-date" class="auto-date" lang="en-US"></div>
                    <div style="overflow-x:auto;">
                        <table><thead><tr><th>اسم الموظف</th><th>الرمز (الحالة)</th><th>إضافي (ساعة)</th><th>إضافي (مبلغ)</th><th>سلفة/استقطاع (د.ع)</th></tr></thead><tbody id="attendance-table-body"></tbody></table>
                    </div>
                    <button class="btn btn-add" style="background:var(--accent-blue);" onclick="saveAttendance()">حفظ سجل اليوم 💾</button>
                </div>
                <div class="card" style="border-top-color: var(--warning-orange);">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <h3>💰 كشف مسيّر الرواتب الدقيق</h3><input type="month" id="hr-payroll-month" onchange="loadPayroll()" lang="en-US">
                    </div>
                    <p style="color:var(--secondary-text); font-weight:bold;">أيام الشهر المعتمدة للحساب: <span id="days-in-month-label" style="color:var(--accent-blue)">-</span> يوم</p>
                    <div style="overflow-x:auto;">
                        <table><thead><tr><th>الموظف والمهنة</th><th>اليومي المستحق</th><th>الشهري المفترض</th><th>حضور(2)</th><th>استراحة(V)</th><th>إجازة(L)</th><th>غياب(X)</th><th>نصف(1)</th><th>مكافآت</th><th>استقطاعات</th><th>الشهري المستحق</th><th>سلف مسلّمة</th><th>الصافي النهائي</th></tr></thead><tbody id="payroll-table-body"></tbody></table>
                    </div>
                </div>
            </div>
            
            <div id="production_panel" class="page">
                <h1 class="header-title">تسجيل وجبات الإنتاج</h1>
                <div class="card" style="border-top-color: var(--success-green); background: #f0fdf4;">
                    <h3>📊 استيراد إنتاج مجمع من Excel</h3>
                    <div class="form-grid" style="align-items: center;">
                        <div class="form-group" id="container-prod-excel-factory"><label>توجيه الإنتاج إلى مخزن:</label><select id="prod-excel-factory" style="font-weight:bold; color:var(--success-green); border:2px solid var(--success-green);"><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                        <div class="form-group" style="flex:2;"><label>ملف الإكسل:</label><input type="file" id="prod-excel-input" accept=".xlsx, .xls, .csv" style="background: white; width:100%;"></div>
                        <div class="form-group"><button class="btn btn-add" style="margin-top:28px;" onclick="processProductionExcel()">رفع ومعالجة 🚀</button></div>
                    </div>
                </div>
                <div class="card">
                    <h3>➕ إضافة إنتاج يدوي</h3>
                    <div class="form-grid" style="background:#f8fafc; padding:15px; border-radius:10px; border:1px solid var(--border-color);">
                        <div class="form-group" id="container-prod-factory"><label>توجيه الإنتاج والخصم لمخزن:</label><select id="prod-factory" style="font-weight:bold;"><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                        <div class="form-group"><label>تاريخ الإنتاج:</label><input type="date" id="prod-date" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>نوع الشفت:</label><select id="prod-shift"><option value="الشفت الصباحي">الشفت الصباحي</option><option value="الشفت المسائي">الشفت المسائي</option></select></div>
                    </div>
                    <div id="production-items-container"></div>
                    <button class="btn-plus btn-add" onclick="addProductionItemRow()">إضافة صنف آخر +</button>
                    <div style="margin-top: 20px;"><button class="btn btn-add" onclick="submitProductionMulti()">اعتماد الإنتاج وتحديث المخازن</button></div>
                </div>
                <div class="card" style="border-top-color: var(--warning-orange);">
                    <h3>✏️ عرض وتعديل الإنتاج السابق</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>من تاريخ:</label><input type="date" id="edit-prod-from" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><label>إلى تاريخ:</label><input type="date" id="edit-prod-to" class="auto-date" lang="en-US"></div>
                        <div class="form-group"><button class="btn" style="background:var(--warning-orange);" onclick="loadProductionForEdit()">جلب السجلات 🔍</button></div>
                    </div>
                    <div style="overflow-x:auto; margin-top:20px;">
                        <table>
                            <thead><tr><th>التاريخ</th><th>المعمل</th><th>الشفت</th><th>القياس</th><th>البراند</th><th>الكمية (كارتون)</th><th>التالف (كغم)</th><th>إجراء</th></tr></thead>
                            <tbody id="edit-prod-body"><tr><td colspan="8" style="text-align:center;">حدد نطاق التاريخ واضغط جلب السجلات</td></tr></tbody>
                        </table>
                    </div>
                </div>
            </div>
            
            <div id="inventory" class="page">
                <h1 class="header-title">أرصدة المخازن وإدارة المواد الخام</h1>
                <div class="card btn-add" style="border-top-color: var(--danger-red); background:#fdf2f8;">
                    <h3 style="margin-top:0;">🛠️ إدارة قوائم المواد الخام (تنعكس عالمياً)</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group"><label>لتعديل/حذف مادة مسجلة:</label><select id="manage-mat-select" onchange="loadMatForManage()"></select></div>
                        <div class="form-group"><label>الاسم (للتعديل أو الإضافة):</label><input type="text" id="manage-mat-name" placeholder="اسم المادة هنا"></div>
                        <div class="form-group"><label>الوحدة:</label><input type="text" id="manage-mat-unit" placeholder="مثال: طن، كغم..."></div>
                    </div>
                    <div class="form-grid" style="margin-top:15px; grid-template-columns: repeat(3, 1fr);">
                        <button class="btn" style="background:var(--success-green);" onclick="manageRawMaterial('add')">إضافة مادة جديدة ➕</button>
                        <button class="btn btn-edit" style="background:var(--accent-blue);" onclick="manageRawMaterial('edit')">حفظ التعديل ✏️</button>
                        <button class="btn btn-del" style="background:var(--danger-red);" onclick="manageRawMaterial('delete')">حذف المادة ❌</button>
                    </div>
                </div>
                <div class="card btn-add" style="border-top-color: var(--accent-blue); background:#f8fafc;">
                    <h3 style="margin-top:0;">➕ إضافة رصيد افتتاحي / تسوية جرد</h3>
                    <div class="form-grid" style="align-items:flex-end;">
                        <div class="form-group" id="container-adj-factory"><label>مخزن المعمل:</label><select id="adj-factory"><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select></div>
                        <div class="form-group"><label>نوع المادة:</label><select id="adj-type" onchange="updateAdjOptions()"><option value="raw">مواد خام ومساعدة</option><option value="finished">أكواب كارتون جاهزة</option></select></div>
                        <div class="form-group"><label>اسم المادة / القياس:</label><select id="adj-name"></select></div>
                        <div class="form-group"><label>الكمية المراد إضافتها:</label><input type="text" inputmode="numeric" class="num-input" id="adj-qty" value="0"></div>
                        <div class="form-group"><button class="btn" style="background:var(--accent-blue);" onclick="submitInventoryAdjustment()">تنفيذ التسوية ✔️</button></div>
                    </div>
                </div>
                <div class="card-grid">
                    <div class="card"><h3>📋 المواد الخام والمساعدة</h3><table><thead><tr><th>المادة</th><th>المعمل</th><th>الوحدة</th><th>الرصيد المتاح</th><th>المؤشر (الحد)</th></tr></thead><tbody id="raw-inv-table"></tbody></table></div>
                    <div class="card"><h3>📦 الأكواب الجاهزة للبيع</h3><table><thead><tr><th>القياس</th><th>المعمل</th><th>الرصيد (كارتون)</th><th>المؤشر (الحد)</th></tr></thead><tbody id="finished-inv-table"></tbody></table></div>
                </div>
            </div>
            
            <div id="bom_calculator" class="page">
                <h1 class="header-title">حاسبة الاستهلاك والمكونات والتكاليف</h1>
                
                <div class="card" style="background: #f8fafc; border-color: var(--success-green);">
                    <div class="form-grid" style="justify-content:center; max-width:800px; margin:0 auto;">
                        <div class="form-group" style="text-align:center;"><label style="font-size:16px;">القياس المطلوب حسابه:</label><select id="bom-calc-size" onchange="updateBomDefaults()" style="font-size:18px; font-weight:bold; text-align:center;"><option value="4">قياس 4oz</option><option value="25">قياس 2.5oz</option><option value="6">قياس 6oz</option></select></div>
                        <div class="form-group" style="text-align:center;"><label style="font-size:16px;">الكمية المستهدفة (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-target-qty-all" value="1" oninput="runDynamicBom()" style="font-size:18px; font-weight:800; color:var(--success-green); text-align:center; border: 2px solid var(--success-green);"></div>
                    </div>
                </div>
                
                <div class="card" style="border-top-color: var(--accent-blue); background:#eff6ff;">
                    <h3>⚖️ نسب استهلاك المواد (كم كارتون تنتج الوحدة؟)</h3>
                    <p style="font-size:13px; color:var(--secondary-text); margin-top:0;">*قم بتعديل الأرقام بناءً على أداء الماكينة لهذا القياس. الحساب يعتمد على (السعر ÷ النسبة)</p>
                    <div class="form-grid">
                        <div class="form-group"><label>إنتاج طن الورق الجانبي (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-side" value="540" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                        <div class="form-group"><label>إنتاج طن الورق القاعدي (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-base" value="2,160" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                        <div class="form-group"><label>إنتاج كغم السلوفان (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-cello" value="23" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                        <div class="form-group"><label>إنتاج كارتون السيم (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-wire" value="4,500" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                        <div class="form-group"><label>إنتاج كغم السيليكون (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-silicon" value="90" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                        <div class="form-group"><label>إنتاج كارتون اللاصق (كارتون):</label><input type="text" inputmode="numeric" class="num-input" id="bom-yield-tape" value="3,600" oninput="runDynamicBom()" style="font-weight:bold; color:var(--accent-blue);"></div>
                    </div>
                </div>

                <div class="card" style="border-top-color: var(--warning-orange);">
    <div style="display:flex; justify-content:space-between; border-bottom: 2px solid var(--warning-orange); padding-bottom:10px; margin-bottom:15px;">
        <h3 style="margin:0;">💰 كلف تكوين الكارتون الخام (شامل الشحن والتخليص)</h3>
        <div style="display:flex; align-items:center; gap:10px; font-weight:bold;"><label style="margin:0;">سعر صرف الدولار العام:</label><input type="text" inputmode="numeric" class="num-input" id="bom-master-rate" value="1,500" oninput="runDynamicBom()" style="width:100px; padding:5px;"></div>
    </div>
    <div class="form-grid">
        <div class="form-group"><label>سعر طن الجانبي (د.ع/طن):</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-side" value="1,300,000" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-side" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر طن القاعدي (د.ع/طن):</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-base" value="1,200,000" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-base" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر كغم السلوفان:</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-cello" value="3,500" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-cello" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر كارتون السيم:</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-wire" value="15,000" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-wire" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر كغم السيليكون:</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-silicon" value="8,000" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-silicon" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر الكارتون الفارغ (للتعبئة):</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-carton" value="250" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-carton" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
        <div class="form-group"><label>سعر كارتون اللاصق:</label><div style="display:flex; gap:5px;"><input type="text" inputmode="numeric" class="num-input" id="bom-price-tape" value="20,000" oninput="runDynamicBom()" style="flex:1;"><select id="bom-curr-tape" onchange="runDynamicBom()"><option value="IQD">د.ع</option><option value="USD">$</option></select></div></div>
    </div>
    
    <!-- الحقول الجديدة: تكاليف الشحن والتخليص لكل قياس -->
    <hr style="border-top: 2px dashed #cbd5e1; margin: 20px 0;">
    <h4>🚢 تكاليف الشحن والتخليص للحاويات (لكل قياس)</h4>
    <div class="form-grid">
        <div class="form-group"><label style="color:#1d4ed8;">شحن حاوية 4oz:</label><input type="text" inputmode="numeric" class="num-input shipping-cost" id="shipping-4oz" value="0" oninput="runDynamicBom()"></div>
        <div class="form-group"><label style="color:#1d4ed8;">تخليص حاوية 4oz:</label><input type="text" inputmode="numeric" class="num-input customs-cost" id="customs-4oz" value="0" oninput="runDynamicBom()"></div>
        <div class="form-group"><label style="color:#7e22ce;">شحن حاوية 6oz:</label><input type="text" inputmode="numeric" class="num-input shipping-cost" id="shipping-6oz" value="0" oninput="runDynamicBom()"></div>
        <div class="form-group"><label style="color:#7e22ce;">تخليص حاوية 6oz:</label><input type="text" inputmode="numeric" class="num-input customs-cost" id="customs-6oz" value="0" oninput="runDynamicBom()"></div>
        <div class="form-group"><label style="color:#ea580c;">شحن حاوية 2.5oz:</label><input type="text" inputmode="numeric" class="num-input shipping-cost" id="shipping-25oz" value="0" oninput="runDynamicBom()"></div>
        <div class="form-group"><label style="color:#ea580c;">تخليص حاوية 2.5oz:</label><input type="text" inputmode="numeric" class="num-input customs-cost" id="customs-25oz" value="0" oninput="runDynamicBom()"></div>
    </div>
    <p style="font-size:13px; color:var(--secondary-text); margin-top:5px;">* يتم إضافة (شحن + تخليص) إلى سعر الطن للورق الجانبي والقاعدي لكل قياس على حدة.</p>
</div>
                
                <div class="card" style="background: #f0fdf4; border: 2px solid #22c55e; padding: 20px; border-radius: 12px;">
                    <h3>📈 التحليل المالي النهائي للكارتون الواحد</h3>
                    <div style="display: flex; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #e2e8f0; font-size: 18px;"><span>كلفة المواد الخام الصافية (تراعي النسب):</span> <span id="val-raw" class="num-input" style="font-weight:bold; border:none; background:transparent;">0</span> د.ع</div>
                    <div style="display: flex; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #e2e8f0; font-size: 18px;"><span>حصة الكارتون من (التشغيلية + الشحن + التخليص):</span> <span id="val-op" class="num-input" style="font-weight:bold; border:none; background:transparent;">0</span> د.ع</div>
                    <div style="display: flex; justify-content: space-between; padding: 12px 0; font-size:24px; font-weight:800; color:var(--success-green); margin-top:10px;">
                        <span>التكلفة الكلية الحقيقية للكارتون:</span> <span id="val-final" class="num-input" style="border:none; background:transparent;">0</span> د.ع
                    </div>
                </div>
            </div>
        </div>

        <script>
            let systemPassword = "";
            let currentInventoryData = { raw: [], finished: [] };
            
            // متغير يحدد مساحة العمل الحالية (all | معمل النجوم | معمل مينا)
            let globalFactoryContext = 'all';

            // -- دوال تنسيق الأرقام الحية --
            function formatNumberInput(e) {
                if(e.target.classList.contains('num-input') && e.target.tagName === 'INPUT') {
                    let val = String(e.target.value).replace(/,/g, '');
                    val = val.replace(/[^\\d.]/g, '');
                    if(val === '') { e.target.value = ''; return; }
                    let parts = val.split('.');
                    let intPart = parts[0];
                    let decPart = parts.length > 1 ? '.' + parts[1] : '';
                    if(intPart !== '') { intPart = BigInt(intPart).toLocaleString('en-US'); }
                    e.target.value = intPart + decPart;
                }
            }
            document.addEventListener('input', formatNumberInput);
            
            function getNum(val) {
                if(!val) return 0;
                let v = String(val).replace(/,/g, '');
                return parseFloat(v) || 0;
            }
            
            function fmtVal(val) {
                let v = Number(val);
                if(isNaN(v)) return '0';
                return v.toLocaleString('en-US', {maximumFractionDigits: 4});
            }

            function setAutoDates() {
                const today = new Date().toISOString().split('T')[0];
                document.querySelectorAll('.auto-date').forEach(el => el.value = today);
                document.getElementById('stmt-from').value = today.slice(0, 4) + "-01-01"; 
                document.getElementById('hr-payroll-month').value = today.slice(0, 7);
                ['edit-prod-from', 'edit-sales-from', 'edit-purch-from', 'list-exp-from'].forEach(id => document.getElementById(id).value = today.slice(0, 7) + "-01");
                ['edit-prod-to', 'edit-sales-to', 'edit-purch-to', 'list-exp-to'].forEach(id => document.getElementById(id).value = today);
            }

            // -- عملية تسجيل الدخول وتوجيه الـ Hub --
            function attemptLogin() {
    const pass = document.getElementById('sys-pass-input').value;
    fetch('/api/auth/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ password: pass }) })
    .then(res => res.json()).then(data => {
        if(data.status === 'success') {
            systemPassword = pass;
            window.userRole = data.role;
            window.userFactory = data.factory; // <-- أضف هذا السطر
            
            document.getElementById('login-container').style.display = 'none';
            
            // إذا كان المستخدم خاصاً بمصنع (ليس 'all')، نتجاوز شاشة الـ Hub
            if (window.userFactory && window.userFactory !== 'all') {
                document.getElementById('hub-container').style.display = 'none';
                document.getElementById('main-sidebar').style.display = 'block';
                document.getElementById('main-content').style.display = 'block';
                globalFactoryContext = window.userFactory;
                applyPermissions();
                // نوجهه مباشرة للصفحة المناسبة
                if(window.userRole === 'مدير') {
                    showPage('dashboard');
                    loadSelectedYearData(new Date().getFullYear());
                } else {
                    showPage('sales');
                }
            } else {
                // المدير الأساسي يظهر له الـ Hub
                document.getElementById('hub-container').style.display = 'flex';
            }
            
            // تطبيق الصلاحيات (إخفاء الأزرار)
            applyPermissions();
            
            // ... باقي الكود ...
        } else {
            document.getElementById('login-err').style.display = 'block';
            document.getElementById('login-err').innerText = data.message || 'الرمز السري غير صحيح ❌';
        }
    });
}
function applyPermissions() {
    // إذا كان المستخدم ليس 'all' (مدير/إداري معمل)، نخفي إدارة المستخدمين
    if (window.userFactory !== 'all') {
        document.getElementById('btn-users_page').style.display = 'none';
        // إخفاء خيارات المصانع الأخرى في القوائم المنسدلة
        document.querySelectorAll('.factory-select').forEach(sel => {
            if (sel.value !== window.userFactory) {
                sel.options.forEach(opt => {
                    if (opt.value !== '' && opt.value !== window.userFactory) {
                        opt.style.display = 'none';
                    }
                });
            }
        });
    }
    
    if (window.userRole === 'إداري') {
        document.getElementById('btn-dashboard').style.display = 'none';
        var salesEditSection = document.getElementById('edit-sales-section');
        if (salesEditSection) salesEditSection.style.display = 'none';
    } else if (window.userRole === 'مدير') {
        document.getElementById('btn-dashboard').style.display = 'block';
        var salesEditSection = document.getElementById('edit-sales-section');
        if (salesEditSection) salesEditSection.style.display = 'block';
    }
}

            function showHub() {
                document.getElementById('main-sidebar').style.display = 'none';
                document.getElementById('main-content').style.display = 'none';
                document.getElementById('hub-container').style.display = 'flex';
            }

            // -- اختيار مساحة العمل --
            function selectWorkspace(context) {
    globalFactoryContext = context;
    document.getElementById('hub-container').style.display = 'none';
    document.getElementById('main-sidebar').style.display = 'block';
    document.getElementById('main-content').style.display = 'block';
    document.getElementById('sidebar-title').innerText = context === 'all' ? 'مجموعة النجوم ومينا' : context;
    applyContextToUI();
    if(window.userRole === 'مدير') {
        showPage('dashboard');
        loadSelectedYearData(new Date().getFullYear());
    } else {
        showPage('sales');
    }
}

            function applyContextToUI() {
                const isSpecific = globalFactoryContext !== 'all';
                const displayStyle = isSpecific ? 'none' : 'flex';
                
                // 1. إخفاء وإظهار فلاتر البحث في الجداول
                document.getElementById('container-edit-sales-factory').style.display = displayStyle;
                document.getElementById('container-edit-purch-factory').style.display = displayStyle;
                document.getElementById('container-stmt-factory').style.display = displayStyle;
                
                // 2. إخفاء وإجبار حقول الإدخال لتكون مطابقة للمعامل المختار
                const entrySelects = ['exp-factory', 'rec-factory', 'prod-factory', 'prod-excel-factory', 'adj-factory'];
                entrySelects.forEach(id => {
                    const el = document.getElementById(id);
                    const container = document.getElementById('container-' + id);
                    if (el) {
                        if (isSpecific) {
                            el.value = globalFactoryContext;
                            if(container) container.style.display = 'none';
                            else el.parentElement.style.display = 'none';
                        } else {
                            if(container) container.style.display = 'flex';
                            else el.parentElement.style.display = 'flex';
                        }
                    }
                });

                // 3. إعادة تهيئة صفوف الإدخال المتعددة بالمعمل المختار
                document.getElementById('sales-items-container').innerHTML = ''; addSalesItemRow();
                document.getElementById('purchases-items-container').innerHTML = ''; addPurchasesItemRow();
                document.getElementById('production-items-container').innerHTML = ''; addProductionItemRow();
            }


            function loadSystemUsers() {
                fetch('/api/users/get', { headers: { 'X-System-Password': systemPassword } }).then(r=>r.json()).then(data=>{
                    if(data.error) return;
                    let html = '';
                    data.users.forEach(u => {
                        html += `<tr><td>${u.username}</td><td><span style="letter-spacing:2px; font-weight:bold;">${u.password}</span></td><td><span style="background:#f1f5f9; padding:5px 10px; border-radius:5px; font-weight:bold;">${u.role}</span></td><td><button class="btn btn-del" style="padding:6px; background:var(--danger-red);" onclick="deleteSystemUser(${u.id})">حذف ❌</button></td></tr>`;
                    });
                    document.getElementById('users-tbody').innerHTML = html || '<tr><td colspan="4" style="text-align:center;">لا يوجد مستخدمين</td></tr>';
                });
            }
            function saveSystemUser() {
                const username = document.getElementById('u-name').value, password = document.getElementById('u-pass').value, role = document.getElementById('u-role').value;
                if(!username || !password) return alert("الرجاء إدخال الاسم والرمز السري");
                fetch('/api/users/save', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({username, password, role}) }).then(r=>r.json()).then(d=>{ alert(d.message); if(d.status==='success') { document.getElementById('u-name').value=''; document.getElementById('u-pass').value=''; loadSystemUsers(); } });
            }
            function deleteSystemUser(id) {
                if(!confirm("هل أنت متأكد من حذف المستخدم من النظام؟")) return;
                fetch('/api/users/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(r=>r.json()).then(d=>{ alert(d.message); if(d.status==='success') loadSystemUsers(); });
            }

            function printInvoice(id, type) {
                let endpoint = type === 'sales' ? '/api/sales/details?id=' : '/api/purchases/details?id=';
                fetch(endpoint + id, { headers: { 'X-System-Password': systemPassword } }).then(r=>r.json()).then(data => {
                    let win = window.open('', '_blank');
                    let html = `<html dir="rtl"><head><title>طباعة فاتورة</title>
                    <style>
                        body{font-family: 'Tajawal', sans-serif; padding: 20px;}
                        .header{text-align:center; border-bottom: 2px solid #000; padding-bottom: 10px; margin-bottom: 20px;}
                        .details{display: flex; justify-content: space-between; margin-bottom: 20px;}
                        table{width: 100%; border-collapse: collapse; margin-bottom: 20px;}
                        th, td{border: 1px solid #000; padding: 8px; text-align: center;}
                        th{background-color: #f0f0f0;}
                    </style></head><body>`;
                    
                    if(type === 'sales') {
                        const s = data.sale;
                        html += `<div class="header"><h2>فاتورة مبيعات #${id}</h2></div>`;
                        html += `<div class="details"><div><strong>اسم العميل:</strong> ${s[0]}<br><strong>التاريخ:</strong> ${s[3]}</div><div><strong>اسم السائق:</strong> ${s[1]}<br><strong>رقم المركبة:</strong> ${s[2]}</div></div>`;
                        html += `<table><thead><tr><th>القياس</th><th>المعمل المصدر</th><th>الكمية (كارتون)</th><th>سعر الوحدة</th><th>الإجمالي</th></tr></thead><tbody>`;
                        let total = 0;
                        data.items.forEach(i => { total += (i[1]*i[2]); html += `<tr><td>${i[0]}</td><td>${i[3]}</td><td>${fmtVal(i[1])}</td><td>${fmtVal(i[2])}</td><td>${fmtVal(i[1]*i[2])}</td></tr>`; });
                        html += `</tbody></table>`;
                        html += `<div><p style="font-weight:bold;">الإجمالي الكلي: ${fmtVal(total)} د.ع</p><p>المبلغ المستلم (الدفعة الأولى): ${fmtVal(s[4])} د.ع</p></div>`;
                    } else {
                        const p = data.purchase;
                        html += `<div class="header"><h2>فاتورة مشتريات #${id}</h2></div>`;
                        html += `<div class="details"><div><strong>اسم المورد:</strong> ${p[0]}<br><strong>التاريخ:</strong> ${p[2]}</div><div><strong>الخزنة المسددة:</strong> ${p[1]}</div></div>`;
                        html += `<table><thead><tr><th>المادة</th><th>القياس / البراند</th><th>المعمل الموجه</th><th>الكمية</th><th>سعر الوحدة</th><th>الإجمالي</th></tr></thead><tbody>`;
                        let rawTotal = 0;
                        data.items.forEach(i => { rawTotal += (i[1]*i[2]); html += `<tr><td>${i[0]}</td><td>${i[3]} / ${i[4]}</td><td>${i[5]}</td><td>${fmtVal(i[1])}</td><td>${fmtVal(i[2])}</td><td>${fmtVal(i[1]*i[2])}</td></tr>`; });
                        html += `</tbody></table>`;
                        let fees = (p[4]+p[5]+p[6]+p[7]);
                        if(fees > 0) html += `<div><p><strong>إجمالي مصاريف الشحن والكمرك والنقل:</strong> ${fmtVal(fees)}</p></div>`;
                        html += `<div><p style="font-weight:bold;">الإجمالي الكلي شامل المصاريف: ${fmtVal(p[8] || rawTotal+fees)} </p><p>المبلغ المدفوع (الدفعة الأولى): ${fmtVal(p[3])} </p></div>`;
                    }
                    html += `</body></html>`;
                    win.document.write(html); win.document.close(); win.focus();
                    setTimeout(() => win.print(), 500);
                });
            }

            function loadWallets() {
                fetch('/api/wallets/get', { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => {
                    let opts = ''; data.wallets.forEach(w => opts += `<option value="${w}">${w}</option>`);
                    document.getElementById('p-wallet').innerHTML = opts; document.getElementById('rec-deposit').innerHTML = opts; document.getElementById('exp-wallet').innerHTML = opts;
                    document.getElementById('trans-from').innerHTML = opts; document.getElementById('trans-to').innerHTML = opts;
                });
            }
            function addNewWallet() {
                const name = document.getElementById('new-wallet-name').value;
                if(!name) return alert('أدخل اسم الخزنة/المنفذ أولاً');
                fetch('/api/wallets/add', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ name }) })
                .then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') { document.getElementById('new-wallet-name').value=''; loadWallets(); } });
            }
            function transferBalance() {
                const data = { date: document.getElementById('trans-date').value, from: document.getElementById('trans-from').value, to: document.getElementById('trans-to').value, amount: getNum(document.getElementById('trans-amount').value), note: document.getElementById('trans-note').value };
                if(data.from === data.to) return alert("لا يمكن التحويل إلى نفس الخزنة!");
                if(data.amount <= 0) return alert("المبلغ غير صحيح!");
                fetch('/api/wallets/transfer', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify(data) }).then(r=>r.json()).then(d=>{ alert(d.message); if(d.status==='success') { document.getElementById('trans-amount').value='0'; document.getElementById('trans-note').value=''; }});
            }

            function loadSelectedYearData(year) { 
                fetch(`/api/reports/annual_data?year=${year}`).then(res => res.json()).then(data => { 
                    document.getElementById('annual-report-section').style.display = 'block'; 
                    document.getElementById('annual-title').innerText = `التقرير المالي لسنة: ${data.year}`; 
                    
                    let nNet = data.factory_perf.nojoom.sales - data.factory_perf.nojoom.purchases - data.factory_perf.nojoom.expenses;
                    let mNet = data.factory_perf.mina.sales - data.factory_perf.mina.purchases - data.factory_perf.mina.expenses;

                    if (globalFactoryContext === 'all') {
                        document.getElementById('combined-dash').style.display = 'grid';
                        document.getElementById('split-dash').style.display = 'grid';
                        document.getElementById('split-dash-title').style.display = 'inline-block';
                        document.getElementById('card-nojoom').style.display = 'block';
                        document.getElementById('card-mina').style.display = 'block';

                        document.getElementById('y-sales').innerText = fmtVal(data.total_sales) + " د.ع"; 
                        document.getElementById('y-purchases').innerText = fmtVal(data.total_purchases) + " د.ع"; 
                        document.getElementById('y-expenses').innerText = fmtVal(data.total_expenses) + " د.ع"; 
                    } else {
                        // إخفاء الـ Combined Dash وعرض معمل واحد فقط
                        document.getElementById('combined-dash').style.display = 'none';
                        document.getElementById('split-dash').style.display = 'grid';
                        document.getElementById('split-dash-title').style.display = 'none';
                        
                        if (globalFactoryContext === 'معمل النجوم') {
                            document.getElementById('card-nojoom').style.display = 'block';
                            document.getElementById('card-mina').style.display = 'none';
                        } else {
                            document.getElementById('card-nojoom').style.display = 'none';
                            document.getElementById('card-mina').style.display = 'block';
                        }
                    }

                    // تحديث أرقام المعامل المنفصلة بكل الأحوال
                    document.getElementById('perf-n-sales').innerText = fmtVal(data.factory_perf.nojoom.sales) + " د.ع";
                    document.getElementById('perf-n-purch').innerText = fmtVal(data.factory_perf.nojoom.purchases) + " د.ع";
                    document.getElementById('perf-n-exp').innerText = fmtVal(data.factory_perf.nojoom.expenses) + " د.ع";
                    document.getElementById('perf-n-net').innerText = fmtVal(nNet) + " د.ع";
                    document.getElementById('perf-n-net').style.color = nNet >= 0 ? '#2563eb' : '#dc2626';
                    
                    document.getElementById('perf-m-sales').innerText = fmtVal(data.factory_perf.mina.sales) + " د.ع";
                    document.getElementById('perf-m-purch').innerText = fmtVal(data.factory_perf.mina.purchases) + " د.ع";
                    document.getElementById('perf-m-exp').innerText = fmtVal(data.factory_perf.mina.expenses) + " د.ع";
                    document.getElementById('perf-m-net').innerText = fmtVal(mNet) + " د.ع";
                    document.getElementById('perf-m-net').style.color = mNet >= 0 ? '#7e22ce' : '#dc2626';

                    let tableHtml = ""; 
                    // الفلترة هنا غير دقيقة بالـ list لكن عرض الكل للرئيسية لا بأس به أو يمكن الاعتماد على التقارير التفصيلية
                    data.sales_list.forEach(s => tableHtml += `<tr><td>${s.customer}</td><td style="font-size:13px; font-weight:bold;">${s.summary}</td><td style="font-weight:700; color:var(--success-green);">${fmtVal(s.total)} د.ع</td><td>${s.date}</td></tr>`); 
                    document.getElementById('y-sales-table').innerHTML = tableHtml || "<tr><td colspan='4'>لا توجد فواتير</td></tr>"; 
                }); 
            }

            function submitExpense() {
                const amount = getNum(document.getElementById('exp-amount').value), desc = document.getElementById('exp-desc').value.trim();
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('exp-factory').value;

                if(!amount || amount <= 0) return alert("الرجاء إدخال مبلغ المصروف بشكل صحيح");
                if(!desc) return alert("الرجاء كتابة بيان أو تفصيل لسبب المصروف");
                fetch('/api/expenses/add', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword },
                    body: JSON.stringify({ date: document.getElementById('exp-date').value, category: document.getElementById('exp-category').value, factory: factory, amount: amount, wallet: document.getElementById('exp-wallet').value, description: desc })
                }).then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') { document.getElementById('exp-amount').value = '0'; document.getElementById('exp-desc').value = ''; loadSelectedYearData(new Date().getFullYear()); } });
            }
            function loadExpenses() {
                const d1 = document.getElementById('list-exp-from').value, d2 = document.getElementById('list-exp-to').value; if(!d1 || !d2) return;
                fetch(`/api/expenses/list?from=${d1}&to=${d2}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => {
                    let h = ''; 
                    data.records.filter(r => globalFactoryContext === 'all' || r.factory === globalFactoryContext || r.factory === 'عام / إدارة').forEach(r => { 
                        let fColor = r.factory === 'معمل النجوم' ? '#1d4ed8' : (r.factory === 'معمل مينا' ? '#7e22ce' : '#64748b'); 
                        h += `<tr><td>${r.date}</td><td style="font-weight:bold;">${r.category}</td><td style="color:${fColor}; font-weight:bold;">${r.factory}</td><td>${r.desc}</td><td style="font-weight:bold; color:var(--danger-red);">${fmtVal(r.amount)}</td><td>${r.wallet}</td><td><button class="btn btn-del" style="padding:6px; font-size:12px; background:var(--danger-red);" onclick="deleteExpense(${r.id})">حذف</button></td></tr>`; 
                    });
                    document.getElementById('expenses-body').innerHTML = h || '<tr><td colspan="7" style="text-align:center;">لا توجد مصاريف</td></tr>';
                });
            }
            function deleteExpense(id) {
                if(!confirm("سيتم حذف المصروف وإرجاع مبلغه. هل أنت متأكد؟")) return;
                fetch('/api/expenses/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(res => res.json()).then(d => { alert(d.message); if(d.status === 'success') { loadExpenses(); loadSelectedYearData(new Date().getFullYear()); } });
            }

            function loadContacts() {
                fetch('/api/contacts/get', { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => {
                    let cOpts = '<option value="">-- كل العملاء --</option>'; data.customers.forEach(c => { cOpts += `<option value="${c.name}" data-id="${c.id}" data-phone="${c.phone}" data-city="${c.city}">${c.name}</option>`; });
                    document.getElementById('s-customer').innerHTML = cOpts.replace('-- كل العملاء --', '-- اختر العميل --'); 
                    document.getElementById('rec-customer').innerHTML = cOpts.replace('-- كل العملاء --', '-- اختر العميل --'); 
                    document.getElementById('edit-customer-list').innerHTML = cOpts.replace('-- كل العملاء --', '-- اختر العميل --');
                    document.getElementById('edit-sales-customer').innerHTML = cOpts;

                    let sOpts = '<option value="">-- كل الموردين --</option>'; data.suppliers.forEach(s => { sOpts += `<option value="${s.name}" data-id="${s.id}" data-phone="${s.phone}" data-city="${s.city}">${s.name}</option>`; });
                    document.getElementById('p-supplier').innerHTML = sOpts.replace('-- كل الموردين --', '-- اختر المورد --'); 
                    document.getElementById('edit-supplier-list').innerHTML = sOpts.replace('-- كل الموردين --', '-- اختر المورد --'); 
                    document.getElementById('edit-purch-supplier').innerHTML = sOpts;
                    
                    loadStatementContacts();
                });
            }
            function loadStatementContacts() { document.getElementById('stmt-name').innerHTML = document.getElementById('stmt-type').value === 'customer' ? document.getElementById('s-customer').innerHTML : document.getElementById('p-supplier').innerHTML; }
            function saveContact(action) {
                const type = document.getElementById('contact-type').value, name = document.getElementById('contact-name').value, phone = document.getElementById('contact-phone').value, city = document.getElementById('contact-city').value, id = document.getElementById('contact-id').value;
                if(!name) return alert("يرجى إدخال اسم الجهة أولاً!"); if(action === 'edit' && !id) return alert("يجب اختيار جهة مسجلة للتعديل عليها!");
                fetch('/api/contacts/save', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ type, action, name, phone, city, id }) }).then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') loadContacts(); });
            }
            function loadContactForEdit(selectEl, type) { if(!selectEl.value) return; const option = selectEl.options[selectEl.selectedIndex]; document.getElementById('contact-type').value = type; document.getElementById('contact-name').value = option.value; document.getElementById('contact-id').value = option.getAttribute('data-id'); document.getElementById('contact-phone').value = option.getAttribute('data-phone') || ''; document.getElementById('contact-city').value = option.getAttribute('data-city') || ''; }
            
            function generateStatement() {
                const party_type = document.getElementById('stmt-type').value, party_name = document.getElementById('stmt-name').value, item_filter = document.getElementById('stmt-filter').value;
                const factory_filter = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('stmt-factory').value;
                const date_from = document.getElementById('stmt-from').value, date_to = document.getElementById('stmt-to').value;
                if(!party_name) return alert("الرجاء اختيار اسم الجهة أولاً");
                fetch('/api/reports/professional_statement', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ party_type, party_name, item_filter, factory_filter, date_from, date_to }) }).then(res => res.json()).then(data => {
                    if(data.status === 'success') {
                        document.getElementById('stmt-result-card').style.display = 'block'; document.getElementById('stmt-title').innerText = `كشف حساب: ${party_name}`; document.getElementById('stmt-final-balance').innerText = fmtVal(data.final_balance); document.getElementById('stmt-final-balance').style.color = party_type === 'customer' ? (data.final_balance >= 0 ? 'var(--success-green)' : 'var(--danger-red)') : (data.final_balance >= 0 ? 'var(--danger-red)' : 'var(--success-green)');
                        let html = ''; data.ledger.forEach(row => { html += `<tr><td>${row.date}</td><td>${row.desc}</td><td class="debit-cell" style="color:var(--danger-red); font-weight:bold;">${row.debit > 0 ? fmtVal(row.debit) : '-'}</td><td class="credit-cell" style="color:var(--success-green); font-weight:bold;">${row.credit > 0 ? fmtVal(row.credit) : '-'}</td><td style="font-weight:bold; font-size:16px;">${fmtVal(row.balance)}</td></tr>`; }); document.getElementById('stmt-body').innerHTML = html || '<tr><td colspan="5" style="text-align:center;">لا توجد حركات</td></tr>';
                    }
                });
            }
            function submitReceipt() { 
    var factory = document.getElementById('rec-factory').value;
    var name = document.getElementById('rec-customer').value;
    var total = getNum(document.getElementById('rec-amount').value);
    var method = document.getElementById('rec-method').value;
    var deposit = document.getElementById('rec-deposit').value;
    var date = document.getElementById('rec-date').value;
    
    if(!name) return alert('الرجاء اختيار العميل');
    if(total <= 0) return alert('المبلغ غير صحيح');

    var payload = {
        date: date,
        customer_name: name,
        amount: total,
        method: method,
        deposit: deposit,
        factory: factory
    };

    // إذا كان التقسيم مفعلاً، نرسل الأقسام بدلاً من factory واحد
    if (factory === 'SPLIT') {
        var n = getNum(document.getElementById('rec-split-n').value);
        var m = getNum(document.getElementById('rec-split-m').value);
        if (!validateSplitReceipt()) return alert('تأكد من تساوي التقسيم مع المبلغ الإجمالي');
        payload.splits = [
            { factory: 'معمل النجوم', amount: n },
            { factory: 'معمل مينا', amount: m }
        ];
        delete payload.factory; // نزيل الحقل القديم
    }

    fetch('/api/accounts/customer/receipt', { 
        method: 'POST', 
        headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, 
        body: JSON.stringify(payload) 
    }).then(res => res.json()).then(data => { 
        if(data.status === 'success') { 
            alert('تم تسجيل السند 💸'); 
            document.getElementById('rec-amount').value = '0';
            document.getElementById('rec-split-n').value = '0';
            document.getElementById('rec-split-m').value = '0';
            document.getElementById('receipt-split-section').style.display = 'none';
            document.getElementById('rec-factory').value = 'عام';
        } else alert(data.message); 
    }); 
}
            function getFactoryBadge(f) { return f === 'معمل النجوم' ? `<span class="badge-nojoom">${f}</span>` : `<span class="badge-mina">${f}</span>`; }
            function fetchRawMaterialsForPurchases() { fetch('/api/inventory/get', { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { let uniqueMats = new Set(); data.raw.forEach(r => uniqueMats.add(`${r.name}|${r.unit}`)); let buyOpts = ''; let manageOpts = '<option value="">-- اختر مادة (ستتأثر في كلا المعملين) --</option>'; uniqueMats.forEach(item => { const parts = item.split('|'); buyOpts += `<option value="${parts[0]}" data-unit="${parts[1]}">${parts[0]}</option>`; manageOpts += `<option value="${parts[0]}" data-unit="${parts[1]}">${parts[0]}</option>`; }); document.getElementById('manage-mat-select').innerHTML = manageOpts; window.rawMaterialsOptions = buyOpts; document.querySelectorAll('.p-mat-name').forEach(select => { const val = select.value; select.innerHTML = buyOpts; select.value = val; }); }); }
            function loadMatForManage() { const sel = document.getElementById('manage-mat-select'); if(!sel.value) return; const opt = sel.options[sel.selectedIndex]; document.getElementById('manage-mat-name').value = opt.value; document.getElementById('manage-mat-unit').value = opt.getAttribute('data-unit') || ''; }
            function manageRawMaterial(action) { const old_name = document.getElementById('manage-mat-select').value, new_name = document.getElementById('manage-mat-name').value, unit = document.getElementById('manage-mat-unit').value; if(action === 'delete' && !confirm(`هل أنت متأكد من حذف المادة نهائياً من كافة المعامل؟`)) return; fetch('/api/inventory/raw_materials/manage', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ action, old_name, new_name, unit }) }).then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') { document.getElementById('manage-mat-name').value=''; document.getElementById('manage-mat-unit').value=''; loadInventoryData(); } }); }
            
            function getStatusDot(stock, reorder) {
                if(reorder <= 0) return `<span class="dot green"></span>`;
                if(stock <= reorder) return `<span class="dot red"></span> نفد/حرج`;
                if(stock <= reorder * 1.5) return `<span class="dot orange"></span> منخفض`;
                return `<span class="dot green"></span> متوفر`;
            }
            function editReorderLevel(type, name, factory, oldLevel) {
                if(window.userRole === 'إداري') return alert("المدير فقط يمكنه تعديل المؤشرات");
                let newVal = prompt(`أدخل الحد الأدنى لتنبيه (${name}) في (${factory}):`, oldLevel);
                if(newVal !== null && !isNaN(newVal)) {
                    fetch('/api/inventory/set_reorder', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({type, name, factory, level: newVal})}).then(r=>r.json()).then(d=>{ alert(d.message); loadInventoryData(); });
                }
            }
            function loadInventoryData() { fetch('/api/inventory/get', { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { currentInventoryData = data; let rHtml = ""; data.raw.filter(r => globalFactoryContext === 'all' || r.factory === globalFactoryContext).forEach(r => rHtml += `<tr><td>${r.name}</td><td>${getFactoryBadge(r.factory)}</td><td>${r.unit}</td><td style="font-weight:800; color:var(--primary-text);">${fmtVal(r.stock)}</td><td>${getStatusDot(r.stock, r.reorder)} <span style="cursor:pointer; color:var(--accent-blue);" class="admin-only" onclick="editReorderLevel('raw', '${r.name}', '${r.factory}', ${r.reorder})">✏️</span></td></tr>`); document.getElementById('raw-inv-table').innerHTML = rHtml; let fHtml = ""; data.finished.filter(f => globalFactoryContext === 'all' || f.factory === globalFactoryContext).forEach(f => fHtml += `<tr><td>${f.size}</td><td>${getFactoryBadge(f.factory)}</td><td style="font-weight:800; color:var(--success-green);">${fmtVal(f.stock)}</td><td>${getStatusDot(f.stock, f.reorder)} <span style="cursor:pointer; color:var(--accent-blue);" class="admin-only" onclick="editReorderLevel('finished', '${f.size}', '${f.factory}', ${f.reorder})">✏️</span></td></tr>`); document.getElementById('finished-inv-table').innerHTML = fHtml; updateAdjOptions(); fetchRawMaterialsForPurchases(); }); }
            function updateAdjOptions() { const type = document.getElementById('adj-type').value, select = document.getElementById('adj-name'); select.innerHTML = ''; let unique = new Set(); if(type === 'raw') currentInventoryData.raw.forEach(r => unique.add(r.name)); else currentInventoryData.finished.forEach(f => unique.add(f.size)); unique.forEach(item => select.innerHTML += `<option value="${item}">${item}</option>`); }
            function submitInventoryAdjustment() { 
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('adj-factory').value;
                fetch('/api/inventory/adjust', { method: 'POST', headers: {'Content-Type': 'application/json', 'X-System-Password': systemPassword}, body: JSON.stringify({ type: document.getElementById('adj-type').value, name: document.getElementById('adj-name').value, factory: factory, qty: getNum(document.getElementById('adj-qty').value) }) }).then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') { document.getElementById('adj-qty').value = '0'; loadInventoryData(); } }); 
            }

            function addSalesItemRow() { 
                const container = document.getElementById('sales-items-container'); 
                const row = document.createElement('div'); row.className = 'item-row'; 
                
                const isSpecific = globalFactoryContext !== 'all';
                const factoryHtml = isSpecific 
                    ? `<select class="item-factory" style="background:#e2e8f0; pointer-events:none;"><option value="${globalFactoryContext}" selected>${globalFactoryContext}</option></select>`
                    : `<select class="item-factory"><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select>`;

                row.innerHTML = `<div class="form-group"><label>المعمل المُصدّر:</label>${factoryHtml}</div><div class="form-group"><label>القياس:</label><select class="item-size"><option value="4oz">4oz</option><option value="2.5oz">2.5oz</option><option value="6oz">6oz</option></select></div><div class="form-group"><label>الكمية (كارتون):</label><input type="text" inputmode="numeric" class="item-qty num-input" value="10" oninput="calculateSalesTotal()"></div><div class="form-group"><label>سعر الكارتون:</label><input type="text" inputmode="numeric" class="item-price num-input" value="35,000" oninput="calculateSalesTotal()"></div><div class="form-group" style="flex: 0; min-width: auto; justify-content: flex-end;"><button class="btn-del" onclick="this.parentElement.parentElement.remove(); calculateSalesTotal();">❌</button></div>`; 
                container.appendChild(row); calculateSalesTotal(); 
            }
            function calculateSalesTotal() { let total = 0; document.querySelectorAll('#sales-items-container .item-row').forEach(row => { total += (getNum(row.querySelector('.item-qty').value) * getNum(row.querySelector('.item-price').value)); }); document.getElementById('s-total-all').value = fmtVal(total); }
            function submitSalesMulti(doPrint) { 
                const customerField = document.getElementById('s-customer').value; if(!customerField) return alert('الرجاء اختيار العميل.'); 
                const items = []; document.querySelectorAll('#sales-items-container .item-row').forEach(row => items.push({ size: row.querySelector('.item-size').value, factory: row.querySelector('.item-factory').value, qty: getNum(row.querySelector('.item-qty').value), price: getNum(row.querySelector('.item-price').value) })); 
                fetch('/api/sales/invoice_multi', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ date: document.getElementById('s-date').value, customer: customerField, driver: document.getElementById('s-driver').value, car_no: document.getElementById('s-car-no').value, total_price: getNum(document.getElementById('s-total-all').value), paid: getNum(document.getElementById('s-paid-all').value), items: items }) }).then(res => res.json()).then(data => { 
                    if(data.status === 'success') { 
                        alert('تم حفظ الفاتورة بنجاح 🧾'); 
                        if(doPrint) printInvoice(data.invoice_id, 'sales');
                        document.getElementById('sales-items-container').innerHTML=''; addSalesItemRow(); 
                        if(window.userRole === 'مدير') showPage('dashboard'); else showPage('sales');
                        loadSelectedYearData(new Date().getFullYear()); 
                    } else alert(data.message); 
                }); 
            }
            function loadSalesForEdit() {
                const d1 = document.getElementById('edit-sales-from').value, d2 = document.getElementById('edit-sales-to').value;
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('edit-sales-factory').value;
                const customer = document.getElementById('edit-sales-customer').value;
                if(!d1 || !d2) return;
                fetch(`/api/sales/list_by_period?from=${d1}&to=${d2}&factory=${encodeURIComponent(factory)}&customer=${encodeURIComponent(customer)}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => {
                    let h = ''; data.records.forEach(r => { h += `<tr><td>${r.id}</td><td><input type="date" id="s-edit-date-${r.id}" value="${r.date}" style="width:110px; padding:5px;" lang="en-US"></td><td>${r.customer}</td><td style="font-size:13px; font-weight:bold; color:var(--accent-blue);">${r.summary}</td><td style="font-weight:bold;">${fmtVal(r.total)}</td><td><input type="text" inputmode="numeric" class="num-input" id="s-edit-paid-${r.id}" value="${fmtVal(r.paid)}" style="width:90px; padding:5px;"></td><td style="display:flex; gap:5px;"><button class="btn btn-edit" style="padding:6px; font-size:12px; background:var(--accent-blue);" onclick="saveSalesEdit(${r.id})" title="حفظ">💾</button><button class="btn btn-edit" style="padding:6px; font-size:12px; background:var(--warning-orange);" onclick="editFullSale(${r.id})" title="تعديل">✏️</button><button class="btn" style="padding:6px; font-size:12px; background:#475569;" onclick="printInvoice(${r.id}, 'sales')">🖨️ طباعة</button><button class="btn btn-del" style="padding:6px; font-size:12px; background:var(--danger-red);" onclick="deleteSale(${r.id})">❌</button></td></tr>`; }); document.getElementById('edit-sales-body').innerHTML = h || '<tr><td colspan="7" style="text-align:center;">لا توجد فواتير</td></tr>';
                });
            }
            function saveSalesEdit(id) { const paid = getNum(document.getElementById(`s-edit-paid-${id}`).value), date = document.getElementById(`s-edit-date-${id}`).value; fetch('/api/sales/update', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id, paid, date}) }).then(res=>res.json()).then(d=>{ alert(d.message); if(d.status==='success') loadSalesForEdit(); }); }
            function deleteSale(id) { if(!confirm("سيتم حذف الفاتورة. هل أنت متأكد؟")) return; fetch('/api/sales/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(res=>res.json()).then(d=>{ alert(d.message); if(d.status==='success') loadSalesForEdit(); }); }
            function editFullSale(id) { if(!confirm("سيتم سحب الفاتورة إلى لوحة الإدخال لتعديلها. هل تريد الاستمرار؟")) return; fetch(`/api/sales/details?id=${id}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { const s = data.sale; document.getElementById('s-customer').value = s[0]; document.getElementById('s-driver').value = s[1]; document.getElementById('s-car-no').value = s[2]; document.getElementById('s-date').value = s[3]; document.getElementById('s-paid-all').value = fmtVal(s[4]); const container = document.getElementById('sales-items-container'); container.innerHTML = ''; data.items.forEach(i => { const row = document.createElement('div'); row.className = 'item-row'; row.innerHTML = `<div class="form-group"><label>المعمل المُصدّر:</label><select class="item-factory"><option value="معمل النجوم" ${i[3]==='معمل النجوم'?'selected':''}>معمل النجوم</option><option value="معمل مينا" ${i[3]==='معمل مينا'?'selected':''}>معمل مينا</option></select></div><div class="form-group"><label>القياس:</label><select class="item-size"><option value="4oz" ${i[0]==='4oz'?'selected':''}>4oz</option><option value="2.5oz" ${i[0]==='2.5oz'?'selected':''}>2.5oz</option><option value="6oz" ${i[0]==='6oz'?'selected':''}>6oz</option></select></div><div class="form-group"><label>الكمية (كارتون):</label><input type="text" inputmode="numeric" class="item-qty num-input" value="${fmtVal(i[1])}" oninput="calculateSalesTotal()"></div><div class="form-group"><label>سعر الكارتون:</label><input type="text" inputmode="numeric" class="item-price num-input" value="${fmtVal(i[2])}" oninput="calculateSalesTotal()"></div><div class="form-group" style="flex: 0; min-width: auto; justify-content: flex-end;"><button class="btn-del" onclick="this.parentElement.parentElement.remove(); calculateSalesTotal();">❌</button></div>`; container.appendChild(row); }); calculateSalesTotal(); fetch('/api/sales/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(r => r.json()).then(() => { loadSalesForEdit(); window.scrollTo({ top: 0, behavior: 'smooth' }); alert("تم سحب الفاتورة!"); }); }); }

            function toggleExtraFees() { const sec = document.getElementById('extra-fees-section'); sec.style.display = sec.style.display === 'none' ? 'grid' : 'none'; }
            function addPurchasesItemRow() { 
                const container = document.getElementById('purchases-items-container'); 
                const row = document.createElement('div'); row.className = 'item-row'; 
                
                const isSpecific = globalFactoryContext !== 'all';
                const factoryHtml = isSpecific 
                    ? `<select class="p-item-factory" style="background:#e2e8f0; pointer-events:none;"><option value="${globalFactoryContext}" selected>${globalFactoryContext}</option></select>`
                    : `<select class="p-item-factory" style="font-weight:bold;"><option value="معمل النجوم">معمل النجوم</option><option value="معمل مينا">معمل مينا</option></select>`;

                row.innerHTML = `<div class="form-group"><label>توجيه للمعمل:</label>${factoryHtml}</div><div class="form-group" style="flex:2;"><label>المادة الخام:</label><select class="p-mat-name" onchange="updateRowUnit(this)">${window.rawMaterialsOptions || '<option value="ورق">ورق</option>'}</select></div><div class="form-group"><label>القياس:</label><select class="p-item-size"><option value="">--عام--</option><option value="4oz">4oz</option><option value="6oz">6oz</option><option value="2.5oz">2.5oz</option></select></div><div class="form-group"><label>البراند:</label><select class="p-item-brand"><option value="">--عام--</option><option value="عيون الغلا">عيون الغلا</option><option value="دايموند">دايموند</option><option value="عادي">عادي</option></select></div><div class="form-group"><label>الكمية:</label><input type="text" inputmode="numeric" class="p-item-qty num-input" value="1" oninput="calculatePurchasesTotal()"></div><div class="form-group"><label>الوحدة:</label><input type="text" class="p-item-unit" value="طن"></div><div class="form-group"><label>سعر الوحدة:</label><input type="text" inputmode="numeric" class="p-item-price num-input" value="1,000" oninput="calculatePurchasesTotal()"></div><div class="form-group" style="flex: 0; min-width: auto; justify-content: flex-end;"><button class="btn-del" onclick="this.parentElement.parentElement.remove(); calculatePurchasesTotal();">❌</button></div>`; 
                container.appendChild(row); updateRowUnit(row.querySelector('.p-mat-name')); calculatePurchasesTotal(); 
            }
            function updateRowUnit(selectEl) { if(selectEl && selectEl.options[selectEl.selectedIndex]) selectEl.parentElement.parentElement.querySelector('.p-item-unit').value = selectEl.options[selectEl.selectedIndex].getAttribute('data-unit') || 'كغم'; }
            function calculatePurchasesTotal() { let rawTotal = 0; document.querySelectorAll('#purchases-items-container .item-row').forEach(row => { rawTotal += (getNum(row.querySelector('.p-item-qty').value) * getNum(row.querySelector('.p-item-price').value)); }); let extraFees = 0; document.querySelectorAll('.p-fee').forEach(inp => extraFees += getNum(inp.value)); document.getElementById('p-total-raw').value = fmtVal(rawTotal + extraFees); }
            function submitPurchasesMulti(doPrint) {
    var supplierField = document.getElementById('p-supplier').value; 
    if(!supplierField) return alert('الرجاء اختيار المورد.');
    
    var isUSD = document.getElementById('p-currency').value === 'USD', 
        exchRate = getNum(document.getElementById('p-exch-rate').value) || 1500;
    var items = []; 
    document.querySelectorAll('#purchases-items-container .item-row').forEach(row => { 
        let rawPrice = getNum(row.querySelector('.p-item-price').value); 
        items.push({ 
            factory: row.querySelector('.p-item-factory').value, 
            material: row.querySelector('.p-mat-name').value, 
            size: row.querySelector('.p-item-size').value, 
            brand: row.querySelector('.p-item-brand').value, 
            qty: getNum(row.querySelector('.p-item-qty').value), 
            unit: row.querySelector('.p-item-unit').value, 
            price_iqd: isUSD ? rawPrice * exchRate : rawPrice 
        }); 
    });
    
    var rawTotal = 0; 
    items.forEach(i => rawTotal += (i.qty * i.price_iqd));
    var fees = { 
        shipping: getNum(document.getElementById('p-fee-shipping').value) * (isUSD ? exchRate : 1), 
        customs: getNum(document.getElementById('p-fee-customs').value) * (isUSD ? exchRate : 1), 
        transport: getNum(document.getElementById('p-fee-transport').value) * (isUSD ? exchRate : 1), 
        unloading: getNum(document.getElementById('p-fee-unloading').value) * (isUSD ? exchRate : 1) 
    };
    var rawPaid = getNum(document.getElementById('p-paid-raw').value);
    var paidInIqd = isUSD ? rawPaid * exchRate : rawPaid;

    var payload = {
        category: document.getElementById('p-category').value,
        date: document.getElementById('p-date').value,
        supplier: supplierField,
        source_wallet: document.getElementById('p-wallet').value,
        total_cost_iqd: rawTotal,
        fees: fees,
        paid_iqd: paidInIqd,
        items: items
    };

    // التحقق من التقسيم
    var splitSection = document.getElementById('purchase-split-section');
    if (splitSection.style.display !== 'none') {
        var n = getNum(document.getElementById('p-split-n').value);
        var m = getNum(document.getElementById('p-split-m').value);
        if (!validatePurchaseSplit()) return alert('تأكد من تساوي التقسيم مع المبلغ المدفوع');
        payload.paid_splits = [
            { factory: 'معمل النجوم', amount: isUSD ? n * exchRate : n },
            { factory: 'معمل مينا', amount: isUSD ? m * exchRate : m }
        ];
    }

    fetch('/api/purchases/invoice_multi', { 
        method: 'POST', 
        headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, 
        body: JSON.stringify(payload) 
    }).then(res => res.json()).then(data => { 
        if(data.status === 'success') { 
            alert('تم الحفظ 🛒'); 
            if(doPrint) printInvoice(data.purchase_id, 'purchase');
            document.getElementById('purchases-items-container').innerHTML=''; 
            addPurchasesItemRow(); 
            document.querySelectorAll('.p-fee').forEach(inp=>inp.value='0');
            document.getElementById('p-paid-raw').value = '0';
            document.getElementById('p-split-n').value = '0';
            document.getElementById('p-split-m').value = '0';
            document.getElementById('purchase-split-section').style.display = 'none';
            if(window.userRole === 'مدير') showPage('dashboard'); 
            else showPage('purchases');
            loadSelectedYearData(new Date().getFullYear()); 
        } else alert(data.message); 
    });
}            function loadPurchasesForEdit() {
                const d1 = document.getElementById('edit-purch-from').value, d2 = document.getElementById('edit-purch-to').value;
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('edit-purch-factory').value;
                const supplier = document.getElementById('edit-purch-supplier').value;
                if(!d1 || !d2) return;
                fetch(`/api/purchases/list_by_period?from=${d1}&to=${d2}&factory=${encodeURIComponent(factory)}&supplier=${encodeURIComponent(supplier)}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => {
                    fetch('/api/wallets/get', { headers: { 'X-System-Password': systemPassword } }).then(r=>r.json()).then(wd => {
                        let h = '', optsTemplate = ''; wd.wallets.forEach(w => optsTemplate += `<option value="${w}">${w}</option>`);
                        data.records.forEach(r => { let sOpts = optsTemplate.replace(`value="${r.wallet}"`, `value="${r.wallet}" selected`); h += `<tr><td>${r.id}</td><td><input type="date" id="p-edit-date-${r.id}" value="${r.date}" style="width:110px; padding:5px;" lang="en-US"></td><td>${r.supplier}</td><td style="font-size:13px; color:var(--danger-red); font-weight:bold;">${r.summary}</td><td style="font-weight:bold;">${fmtVal(r.total)}</td><td><select id="p-edit-wallet-${r.id}" style="width:100px; padding:5px;">${sOpts}</select></td><td><input type="text" inputmode="numeric" class="num-input" id="p-edit-paid-${r.id}" value="${fmtVal(r.paid)}" style="width:90px; padding:5px;"></td><td style="display:flex; gap:5px;"><button class="btn btn-edit" style="padding:6px; font-size:12px; background:var(--accent-blue);" onclick="savePurchasesEdit(${r.id})" title="حفظ">💾</button><button class="btn btn-edit" style="padding:6px; font-size:12px; background:var(--warning-orange);" onclick="editFullPurchase(${r.id})" title="تعديل">✏️</button><button class="btn" style="padding:6px; font-size:12px; background:#475569;" onclick="printInvoice(${r.id}, 'purchase')">🖨️ طباعة</button><button class="btn btn-del" style="padding:6px; font-size:12px; background:var(--danger-red);" onclick="deletePurchase(${r.id})">❌</button></td></tr>`; }); document.getElementById('edit-purch-body').innerHTML = h || '<tr><td colspan="8" style="text-align:center;">لا توجد فواتير</td></tr>';
                    });
                });
            }
            function savePurchasesEdit(id) { const paid = getNum(document.getElementById(`p-edit-paid-${id}`).value), date = document.getElementById(`p-edit-date-${id}`).value, wallet = document.getElementById(`p-edit-wallet-${id}`).value; fetch('/api/purchases/update', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id, paid, date, wallet}) }).then(res=>res.json()).then(d=>{ alert(d.message); if(d.status==='success') loadPurchasesForEdit(); }); }
            function deletePurchase(id) { if(!confirm("سيتم حذف الفاتورة وخصم المواد من المعامل المحددة. متأكد؟")) return; fetch('/api/purchases/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(res=>res.json()).then(d=>{ alert(d.message); if(d.status==='success') loadPurchasesForEdit(); }); }
            function editFullPurchase(id) { if(!confirm("سيتم سحب الفاتورة إلى لوحة الإدخال. هل تريد الاستمرار؟")) return; fetch(`/api/purchases/details?id=${id}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { const p = data.purchase; document.getElementById('p-supplier').value = p[0]; document.getElementById('p-wallet').value = p[1]; document.getElementById('p-date').value = p[2]; document.getElementById('p-paid-raw').value = fmtVal(p[3]); document.getElementById('p-fee-shipping').value = fmtVal(p[4]); document.getElementById('p-fee-customs').value = fmtVal(p[5]); document.getElementById('p-fee-transport').value = fmtVal(p[6]); document.getElementById('p-fee-unloading').value = fmtVal(p[7]); if(p[4]>0 || p[5]>0 || p[6]>0 || p[7]>0) { document.getElementById('extra-fees-section').style.display = 'grid'; } const container = document.getElementById('purchases-items-container'); container.innerHTML = ''; data.items.forEach(i => { const row = document.createElement('div'); row.className = 'item-row'; row.innerHTML = `<div class="form-group"><label>توجيه للمعمل:</label><select class="p-item-factory" style="font-weight:bold;"><option value="معمل النجوم" ${i[5]==='معمل النجوم'?'selected':''}>معمل النجوم</option><option value="معمل مينا" ${i[5]==='معمل مينا'?'selected':''}>معمل مينا</option></select></div><div class="form-group" style="flex:2;"><label>المادة الخام:</label><select class="p-mat-name" onchange="updateRowUnit(this)">${window.rawMaterialsOptions}</select></div><div class="form-group"><label>القياس:</label><select class="p-item-size"><option value="">--عام--</option><option value="4oz" ${i[3]==='4oz'?'selected':''}>4oz</option><option value="6oz" ${i[3]==='6oz'?'selected':''}>6oz</option><option value="2.5oz" ${i[3]==='2.5oz'?'selected':''}>2.5oz</option></select></div><div class="form-group"><label>البراند:</label><select class="p-item-brand"><option value="">--عام--</option><option value="عيون الغلا" ${i[4]==='عيون الغلا'?'selected':''}>عيون الغلا</option><option value="دايموند" ${i[4]==='دايموند'?'selected':''}>دايموند</option><option value="عادي" ${i[4]==='عادي'?'selected':''}>عادي</option></select></div><div class="form-group"><label>الكمية:</label><input type="text" inputmode="numeric" class="p-item-qty num-input" value="${fmtVal(i[1])}" oninput="calculatePurchasesTotal()"></div><div class="form-group"><label>الوحدة:</label><input type="text" class="p-item-unit" value=""></div><div class="form-group"><label>سعر الوحدة:</label><input type="text" inputmode="numeric" class="p-item-price num-input" value="${fmtVal(i[2])}" oninput="calculatePurchasesTotal()"></div><div class="form-group" style="flex: 0; min-width: auto; justify-content: flex-end;"><button class="btn-del" onclick="this.parentElement.parentElement.remove(); calculatePurchasesTotal();">❌</button></div>`; container.appendChild(row); row.querySelector('.p-mat-name').value = i[0]; updateRowUnit(row.querySelector('.p-mat-name')); }); calculatePurchasesTotal(); fetch('/api/purchases/delete', { method:'POST', headers:{'Content-Type':'application/json', 'X-System-Password':systemPassword}, body:JSON.stringify({id}) }).then(r => r.json()).then(() => { loadPurchasesForEdit(); window.scrollTo({ top: 0, behavior: 'smooth' }); alert("تم سحب الفاتورة!"); }); }); }

            function processProductionExcel() { 
                const fileInput = document.getElementById('prod-excel-input');
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('prod-excel-factory').value;
                if (!fileInput.files.length) return alert("الرجاء اختيار ملف إكسل أولاً!"); const reader = new FileReader(); reader.onload = function(e) { const data = new Uint8Array(e.target.result), workbook = XLSX.read(data, { type: 'array' }), worksheet = workbook.Sheets[workbook.SheetNames[0]]; const rawRows = XLSX.utils.sheet_to_json(worksheet, { header: 1 }), processedRecords = []; for (let i = 1; i < rawRows.length; i++) { const row = rawRows[i]; if (!row || row.length < 5) continue; let rawDate = row[0]; if (typeof rawDate === 'number' && rawDate > 30000) { rawDate = new Date((Math.floor(rawDate - 25569) * 86400) * 1000).toISOString().split('T')[0]; } else if (rawDate) { rawDate = String(rawDate).trim(); } if (rawDate) processedRecords.push({ date: rawDate, shift: row[1] ? String(row[1]).trim() : 'الشفت الصباحي', size: row[2] ? String(row[2]).trim() : '4oz', brand: row[3] ? String(row[3]).trim() : 'عادي', qty: row[4] ? parseInt(row[4]) : 0, waste: row[5] ? parseFloat(row[5]) : 0 }); } if(processedRecords.length === 0) return alert("فشلت المعالجة، تأكد من عمود التاريخ!"); fetch('/api/production/import_excel_bulk', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ records: processedRecords, factory: factory }) }).then(res => res.json()).then(resData => { alert(resData.message); if (resData.status === 'success') { fileInput.value = ''; if(window.userRole === 'مدير') showPage('dashboard'); else showPage('production_panel'); loadSelectedYearData(new Date().getFullYear()); } }); }; reader.readAsArrayBuffer(fileInput.files[0]); 
            }
            function loadProductionForEdit() { const date_from = document.getElementById('edit-prod-from').value, date_to = document.getElementById('edit-prod-to').value; if(!date_from || !date_to) return alert("يرجى تحديد فترة التاريخ"); fetch(`/api/production/list_by_period?from=${date_from}&to=${date_to}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { let html = ''; data.records.filter(r => globalFactoryContext === 'all' || r.factory === globalFactoryContext).forEach(r => { html += `<tr><td>${r.date}</td><td>${getFactoryBadge(r.factory)}</td><td>${r.shift}</td><td>${r.size}</td><td>${r.brand}</td><td><input type="text" inputmode="numeric" class="num-input" id="edit-qty-${r.id}" value="${fmtVal(r.qty)}" style="width:80px; padding:5px;"></td><td><input type="text" inputmode="numeric" class="num-input" id="edit-waste-${r.id}" value="${fmtVal(r.waste)}" style="width:80px; padding:5px; color:red;"></td><td><button class="btn btn-edit" style="padding:8px; font-size:12px; background:var(--accent-blue);" onclick="saveProductionEdit(${r.id})">حفظ 🔄</button></td></tr>`; }); document.getElementById('edit-prod-body').innerHTML = html || '<tr><td colspan="8" style="text-align:center;">لا توجد سجلات</td></tr>'; }); }
            function saveProductionEdit(id) { const newQty = getNum(document.getElementById(`edit-qty-${id}`).value), newWaste = getNum(document.getElementById(`edit-waste-${id}`).value); fetch('/api/production/update', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ id: id, qty: newQty, waste: newWaste }) }).then(res => res.json()).then(data => { alert(data.message); }); }
            function addProductionItemRow() { 
                const container = document.getElementById('production-items-container');
                const row = document.createElement('div'); row.className = 'item-row'; 
                
                const isSpecific = globalFactoryContext !== 'all';
                const factoryHtml = isSpecific 
                    ? `<select class="prod-item-factory" style="background:#e2e8f0; pointer-events:none;"><option value="${globalFactoryContext}" selected>${globalFactoryContext}</option></select>`
                    : `<select class="prod-item-factory" style="display:none;"><option value=""></option></select>`;

                row.innerHTML = `${factoryHtml}<div class="form-group"><label>القياس:</label><select class="prod-item-size"><option value="4oz">4oz</option><option value="2.5oz">2.5oz</option><option value="6oz">6oz</option></select></div><div class="form-group"><label>البراند:</label><select class="prod-item-carton"><option value="عيون الغلا">عيون الغلا</option><option value="دايموند">دايموند</option><option value="عادي">عادي</option><option value="الشارقة">الشارقة</option><option value="الغدير">الغدير</option></select></div><div class="form-group"><label>إنتاج صالح (كارتون):</label><input type="text" inputmode="numeric" class="prod-item-qty num-input" value="50"></div><div class="form-group"><label>كمية التالف (كغم):</label><input type="text" inputmode="numeric" class="prod-item-waste num-input" value="0" style="color:var(--danger-red); font-weight:bold;"></div><div class="form-group" style="flex: 0; min-width: auto; justify-content: flex-end;"><button class="btn-del" onclick="if(document.querySelectorAll('#production-items-container .item-row').length > 1) { this.parentElement.parentElement.remove(); }">حذف ❌</button></div>`; 
                container.appendChild(row); 
            }
            function submitProductionMulti() { 
                const factory = globalFactoryContext !== 'all' ? globalFactoryContext : document.getElementById('prod-factory').value;
                const items = []; document.querySelectorAll('#production-items-container .item-row').forEach(row => items.push({ size: row.querySelector('.prod-item-size').value, carton_type: row.querySelector('.prod-item-carton').value, qty: getNum(row.querySelector('.prod-item-qty').value), waste: getNum(row.querySelector('.prod-item-waste').value) })); 
                fetch('/api/production/add_multi', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({date: document.getElementById('prod-date').value, shift: document.getElementById('prod-shift').value, factory: factory, items: items}) }).then(res => res.json()).then(data => { alert(data.message); if(data.status === 'success') { document.getElementById('production-items-container').innerHTML = ''; addProductionItemRow(); if(window.userRole === 'مدير') showPage('dashboard'); else showPage('production_panel'); loadSelectedYearData(new Date().getFullYear()); } }); 
            }

            function updateBomDefaults() {
                const s = document.getElementById('bom-calc-size').value;
                if(s === '4') {
                    document.getElementById('bom-yield-side').value = '540'; document.getElementById('bom-yield-base').value = '2,160';
                    document.getElementById('bom-yield-cello').value = '23'; document.getElementById('bom-yield-wire').value = '4,500';
                    document.getElementById('bom-yield-silicon').value = '90'; document.getElementById('bom-yield-tape').value = '3,600';
                } else if(s === '25') {
                    document.getElementById('bom-yield-side').value = '600'; document.getElementById('bom-yield-base').value = '2,727';
                    document.getElementById('bom-yield-cello').value = '26'; document.getElementById('bom-yield-wire').value = '6,000';
                    document.getElementById('bom-yield-silicon').value = '120'; document.getElementById('bom-yield-tape').value = '5,000';
                } else if(s === '6') {
                    document.getElementById('bom-yield-side').value = '480'; document.getElementById('bom-yield-base').value = '1,714';
                    document.getElementById('bom-yield-cello').value = '20'; document.getElementById('bom-yield-wire').value = '3,200';
                    document.getElementById('bom-yield-silicon').value = '68'; document.getElementById('bom-yield-tape').value = '2,666';
                }
                runDynamicBom();
            }

            function runDynamicBom() { 
    const masterRate = getNum(document.getElementById('bom-master-rate').value) || 1500; 
    function getP(idBase) { 
        let v = getNum(document.getElementById('bom-price-' + idBase).value) || 0; 
        return document.getElementById('bom-curr-' + idBase).value === 'USD' ? v * masterRate : v; 
    } 
    const y_side = getNum(document.getElementById('bom-yield-side').value) || 1;
    const y_base = getNum(document.getElementById('bom-yield-base').value) || 1;
    const y_cello = getNum(document.getElementById('bom-yield-cello').value) || 1;
    const y_wire = getNum(document.getElementById('bom-yield-wire').value) || 1;
    const y_silicon = getNum(document.getElementById('bom-yield-silicon').value) || 1;
    const y_tape = getNum(document.getElementById('bom-yield-tape').value) || 1;
    const totalOpCost = getNum(document.getElementById('op-rent').value) + getNum(document.getElementById('op-salaries').value) + getNum(document.getElementById('op-misc').value) + getNum(document.getElementById('op-shipping').value) + getNum(document.getElementById('op-customs').value);
    
    // قراءة تكاليف الشحن والتخليص لكل قياس
    const shipping = { 
        '4oz': getNum(document.getElementById('shipping-4oz').value) || 0, 
        '6oz': getNum(document.getElementById('shipping-6oz').value) || 0, 
        '25oz': getNum(document.getElementById('shipping-25oz').value) || 0 
    };
    const customs = { 
        '4oz': getNum(document.getElementById('customs-4oz').value) || 0, 
        '6oz': getNum(document.getElementById('customs-6oz').value) || 0, 
        '25oz': getNum(document.getElementById('customs-25oz').value) || 0 
    };
    
    // دالة لحساب كلفة المواد الخام لكل قياس (مع إضافة الشحن والتخليص)
    function getRawCostForSize(size) {
        let extraCost = (shipping[size] || 0) + (customs[size] || 0);
        let sidePrice = getP('side') + extraCost / 2;
        let basePrice = getP('base') + extraCost / 2;
        return (sidePrice / y_side) + 
               (basePrice / y_base) + 
               (getP('cello') / y_cello) + 
               (getP('wire') / y_wire) + 
               (getP('silicon') / y_silicon) + 
               (getP('tape') / y_tape) + 
               getP('carton');
    }
    
    const machines = { 
        '4oz': getNum(document.getElementById('machines-4oz').value) || 0, 
        '6oz': getNum(document.getElementById('machines-6oz').value) || 0, 
        '25oz': getNum(document.getElementById('machines-25oz').value) || 0 
    };
    const totalMachines = machines['4oz'] + machines['6oz'] + machines['25oz'];
    const expectedProd = { 
        '4oz': getNum(document.getElementById('prod-expected-4oz').value) || 1, 
        '6oz': getNum(document.getElementById('prod-expected-6oz').value) || 1, 
        '25oz': getNum(document.getElementById('prod-expected-25oz').value) || 1 
    };
    const selectedSize = document.getElementById('bom-calc-size').value;
    const sizeMap = { '4': '4oz', '25': '25oz', '6': '6oz' };
    const currentSize = sizeMap[selectedSize] || '4oz';
    
    let results = {};
    if (totalMachines > 0) {
        for (let size in machines) {
            let weight = machines[size] / totalMachines;
            let shareOp = totalOpCost * weight;
            let prod = expectedProd[size];
            let opPerUnit = shareOp / prod;
            results[size] = { opCost: opPerUnit };
        }
    } else {
        let count = Object.keys(machines).length;
        for (let size in machines) {
            let shareOp = totalOpCost / count;
            let prod = expectedProd[size];
            let opPerUnit = shareOp / prod;
            results[size] = { opCost: opPerUnit };
        }
    }
    
    let grid = document.getElementById('bom-results-grid');
    if (!grid) {
        let container = document.getElementById('bom-results-container');
        if (!container) {
            const lastCard = document.querySelector('.card:last-child');
            container = document.createElement('div');
            container.id = 'bom-results-container';
            container.innerHTML = `<div id="bom-results-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-top: 20px;"></div>`;
            lastCard.parentNode.insertBefore(container, lastCard.nextSibling);
        }
        grid = document.getElementById('bom-results-grid');
    }
    grid.innerHTML = '';
    const sizeNames = { '4oz': '4oz', '6oz': '6oz', '25oz': '2.5oz' };
    const sizeColors = { '4oz': '#1d4ed8', '6oz': '#7e22ce', '25oz': '#ea580c' };
    for (let size in results) {
        const rawCost = getRawCostForSize(size);
        const opCost = results[size].opCost;
        const totalCost = rawCost + opCost;
        const card = document.createElement('div');
        card.className = 'card';
        card.style.borderTop = `4px solid ${sizeColors[size]}`;
        card.innerHTML = `<h4 style="color:${sizeColors[size]};">📏 قياس ${sizeNames[size]}</h4>
            <div style="display:flex; justify-content:space-between; padding:5px 0;"><span>كلفة المواد الخام للكرتون:</span><span class="num-input" style="font-weight:bold;">${fmtVal(rawCost)} د.ع</span></div>
            <div style="display:flex; justify-content:space-between; padding:5px 0;"><span>حصة التكاليف التشغيلية للكرتون:</span><span class="num-input" style="font-weight:bold;">${fmtVal(opCost)} د.ع</span></div>
            <div style="display:flex; justify-content:space-between; padding:10px 0; border-top:2px solid #e2e8f0; font-size:18px; font-weight:800; color:${sizeColors[size]};"><span>التكلفة الكلية للكرتون:</span><span class="num-input" style="font-weight:bold; border:none; background:transparent;">${fmtVal(totalCost)} د.ع</span></div>`;
        grid.appendChild(card);
    }
    const currentRaw = getRawCostForSize(currentSize);
    const currentOp = results[currentSize] ? results[currentSize].opCost : 0;
    const currentTotal = currentRaw + currentOp;
    document.getElementById('val-raw').innerText = fmtVal(currentRaw);
    document.getElementById('val-op').innerText = fmtVal(currentOp);
    document.getElementById('val-final').innerText = fmtVal(currentTotal);
}

            function loadHRData() { 
                fetch('/api/hr/employees/get', { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { 
                    let html = ''; data.employees.forEach(emp => { 
                        html += `<tr><td style="font-weight:bold;">${emp.name} <br><small style="color:var(--secondary-text)">(${emp.salary_type})</small></td>
                        <td><select class="att-status" data-empid="${emp.id}"><option value="">-</option><option value="2">2 (حضور)</option><option value="V">V (استراحة)</option><option value="L">L (إجازة)</option><option value="X">X (غياب)</option><option value="1">1 (نصف يوم)</option></select></td>
                        <td><input type="text" inputmode="numeric" class="att-oth num-input" value="0" style="width:60px; text-align:center;"></td>
                        <td><input type="text" inputmode="numeric" class="att-otm num-input" value="0" style="width:70px; text-align:center;"></td>
                        <td><input type="text" inputmode="numeric" class="att-adv num-input" value="0" style="width:80px; text-align:center; color:var(--danger-red); font-weight:bold;"></td></tr>`; 
                    }); document.getElementById('attendance-table-body').innerHTML = html; 
                }); 
            }
            function addEmployee() {
                const name = document.getElementById('hr-emp-name').value.trim();
                const job = document.getElementById('hr-emp-job').value;
                const salaryType = document.getElementById('hr-emp-salary-type').value;
                const rateRaw = document.getElementById('hr-emp-rate').value;
                
                if (!name) {
                    alert("يرجى إدخال اسم الموظف");
                    return;
                }
                if (!rateRaw) {
                    alert("يرجى إدخال مقدار الراتب");
                    return;
                }
                
                const rate = rateRaw.replace(/,/g, '').trim();
                if (isNaN(rate) || parseFloat(rate) <= 0) {
                    alert("الرجاء إدخال راتب صحيح (أرقام فقط)");
                    return;
                }

                fetch('/api/hr/employees/add', { 
                    method: 'POST', 
                    headers: { 
                        'Content-Type': 'application/json', 
                        'X-System-Password': systemPassword 
                    }, 
                    body: JSON.stringify({ 
                        name: name, 
                        job_title: job, 
                        daily_rate: rate, 
                        salary_type: salaryType 
                    }) 
                })
                .then(res => res.json())
                .then(data => { 
                    alert(data.message); 
                    if (data.status === 'success') { 
                        document.getElementById('hr-emp-name').value = ''; 
                        document.getElementById('hr-emp-rate').value = '0'; 
                        loadHRData(); // تحديث قائمة الموظفين
                    } 
                })
                .catch(err => {
                    alert("حدث خطأ في الاتصال بالخادم");
                    console.error(err);
                });
            }
            function saveAttendance() { 
                const records = []; document.querySelectorAll('#attendance-table-body tr').forEach(row => { 
                    records.push({ emp_id: row.querySelector('.att-status').getAttribute('data-empid'), status: row.querySelector('.att-status').value, ot_hours: getNum(row.querySelector('.att-oth').value), ot_manual: getNum(row.querySelector('.att-otm').value), advance: getNum(row.querySelector('.att-adv').value) }); 
                }); 
                fetch('/api/hr/attendance/save', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-System-Password': systemPassword }, body: JSON.stringify({ date: document.getElementById('hr-att-date').value, attendance_records: records }) }).then(res => res.json()).then(data => { alert(data.message); loadPayroll(); }); 
            }
            function loadPayroll() { 
                const month = document.getElementById('hr-payroll-month').value; if(!month) return; 
                fetch(`/api/hr/payroll/get?month=${month}`, { headers: { 'X-System-Password': systemPassword } }).then(res => res.json()).then(data => { 
                    document.getElementById('days-in-month-label').innerText = data.days_in_month.toLocaleString('en-US');
                    let html = ''; data.payroll.forEach(p => { 
                        html += `<tr><td style="font-weight:bold;">${p.name}<br><small>${p.job}</small></td>
                        <td>${fmtVal(p.actual_daily)}</td>
                        <td>${fmtVal(p.expected_monthly)}</td>
                        <td style="color:var(--success-green); font-weight:bold;">${p.days_2}</td><td>${p.days_v}</td><td style="color:var(--accent-blue);">${p.days_l}</td><td style="color:var(--danger-red); font-weight:bold;">${p.days_x}</td><td style="color:var(--warning-orange);">${p.days_1}</td>
                        <td style="color:var(--success-green)">+${fmtVal(p.additions)}</td>
                        <td style="color:var(--danger-red)">-${fmtVal(p.deductions)}</td>
                        <td style="font-weight:bold;">${fmtVal(p.accrued)}</td>
                        <td style="color:var(--danger-red); font-weight:bold;">-${fmtVal(p.advances)}</td>
                        <td style="font-size:16px; font-weight:900; color:var(--accent-blue); background:#eff6ff; border-radius:8px;">${fmtVal(p.net_salary)}</td></tr>`; 
                    }); document.getElementById('payroll-table-body').innerHTML = html || "<tr><td colspan='13'>لا توجد بيانات لهذا الشهر</td></tr>"; 
                }); 
            }

            function showPage(pageId) {
    // منع الإداري من فتح الداشبورد
    if (pageId === 'dashboard' && window.userRole === 'إداري') {
        alert('غير مصرح لك بعرض لوحة التحكم');
        return;
    }
    
    // باقي الكود الأصلي:
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.sidebar button').forEach(b => b.classList.remove('active'));
    document.getElementById(pageId).classList.add('active');
    document.getElementById('btn-' + pageId).classList.add('active');
    if(pageId === 'inventory') loadInventoryData();
    if(pageId === 'bom_calculator') { updateBomDefaults(); runDynamicBom(); }
    if(pageId === 'hr_page') { loadHRData(); loadPayroll(); }
    if(pageId === 'expenses_page') loadExpenses();
    if(pageId === 'users_page') loadSystemUsers();
}
// دوال التقسيم للمقبوضات (العميل)
function toggleReceiptSplit() {
    var val = document.getElementById('rec-factory').value;
    var section = document.getElementById('receipt-split-section');
    if (val === 'SPLIT') {
        section.style.display = 'block';
        document.getElementById('rec-split-n').value = '0';
        document.getElementById('rec-split-m').value = '0';
        validateSplitReceipt();
    } else {
        section.style.display = 'none';
    }
}

function updateSplitTotals() {
    var total = getNum(document.getElementById('rec-amount').value);
    // إذا كان التقسيم مفعلاً، نقسم تلقائياً مناصفة أو نترك المستخدم يعدل
    var sec = document.getElementById('receipt-split-section');
    if (sec.style.display === 'block') {
        var n = document.getElementById('rec-split-n');
        var m = document.getElementById('rec-split-m');
        // فقط إذا كان المستخدم لم يلمسهما بعد، نضع نصفين
        if (getNum(n.value) === 0 && getNum(m.value) === 0 && total > 0) {
            var half = total / 2;
            n.value = fmtVal(half);
            m.value = fmtVal(half);
        }
        validateSplitReceipt();
    }
}

function validateSplitReceipt() {
    var total = getNum(document.getElementById('rec-amount').value);
    var n = getNum(document.getElementById('rec-split-n').value);
    var m = getNum(document.getElementById('rec-split-m').value);
    var msg = document.getElementById('rec-split-msg');
    if (Math.abs((n + m) - total) > 0.01) {
        msg.innerText = '⚠️ مجموع التقسيمات (' + fmtVal(n+m) + ') لا يساوي المبلغ الإجمالي (' + fmtVal(total) + ')';
        msg.style.color = 'var(--danger-red)';
        return false;
    } else {
        msg.innerText = '✅ التقسيم متوازن (' + fmtVal(n) + ' + ' + fmtVal(m) + ' = ' + fmtVal(total) + ')';
        msg.style.color = 'var(--success-green)';
        return true;
    }
}

// دوال التقسيم للمدفوعات (المورد)
function togglePurchaseSplit() {
    var section = document.getElementById('purchase-split-section');
    if (section.style.display === 'none') {
        section.style.display = 'block';
        var total = getNum(document.getElementById('p-paid-raw').value);
        var half = total / 2;
        document.getElementById('p-split-n').value = fmtVal(half);
        document.getElementById('p-split-m').value = fmtVal(half);
        validatePurchaseSplit();
    } else {
        section.style.display = 'none';
    }
}

function updatePurchaseSplitTotals() {
    var total = getNum(document.getElementById('p-paid-raw').value);
    var section = document.getElementById('purchase-split-section');
    if (section.style.display === 'block') {
        var n = document.getElementById('p-split-n');
        var m = document.getElementById('p-split-m');
        if (getNum(n.value) === 0 && getNum(m.value) === 0 && total > 0) {
            var half = total / 2;
            n.value = fmtVal(half);
            m.value = fmtVal(half);
        }
        validatePurchaseSplit();
    }
}

function validatePurchaseSplit() {
    var total = getNum(document.getElementById('p-paid-raw').value);
    var n = getNum(document.getElementById('p-split-n').value);
    var m = getNum(document.getElementById('p-split-m').value);
    var msg = document.getElementById('p-split-msg');
    if (Math.abs((n + m) - total) > 0.01) {
        msg.innerText = '⚠️ مجموع التقسيمات (' + fmtVal(n+m) + ') لا يساوي المبلغ المدفوع (' + fmtVal(total) + ')';
        msg.style.color = 'var(--danger-red)';
        return false;
    } else {
        msg.innerText = '✅ التقسيم متوازن (' + fmtVal(n) + ' + ' + fmtVal(m) + ' = ' + fmtVal(total) + ')';
        msg.style.color = 'var(--success-green)';
        return true;
    }
}        
</script>
    </body>
    </html>
    '''

if __name__ == '__main__':
    init_db()
    # تم تعطيل وضع التصحيح حماية للبيانات
    app.run(debug=False, port=5000)