# Factory ERP — Full Rebuild Plan

## Overview

Rebuilding `reports_app.py` (~2800 lines, Flask + SQLite + inline HTML/JS) into a production-grade modular system using **FastAPI + PostgreSQL + React**.

---

## Target Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.12+) |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 + Alembic |
| Auth | JWT (access + refresh tokens) + bcrypt |
| Frontend | React 19 + Vite + TypeScript |
| API Docs | Swagger (auto-generated at `/docs`) |
| Containerization | Docker + docker-compose |
| Testing | pytest + pytest-asyncio + Vitest |

---

## Project Structure

```
C:\Users\AHC\Desktop\Factory_ERP\Factory_ERP\
├── backend/
│   ├── app/
│   │   ├── main.py                 # App entrypoint + CORS + middleware
│   │   ├── config.py               # pydantic-settings (.env)
│   │   ├── database.py             # SQLAlchemy engine + session
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── wallet.py
│   │   │   ├── inventory.py
│   │   │   ├── sales.py
│   │   │   ├── purchase.py
│   │   │   ├── production.py
│   │   │   ├── expense.py
│   │   │   ├── contact.py
│   │   │   ├── finance.py
│   │   │   └── hr.py
│   │   ├── schemas/               # Pydantic request/response
│   │   ├── routers/               # API route handlers
│   │   ├── core/
│   │   │   ├── security.py        # JWT + password hashing
│   │   │   ├── permissions.py     # RBAC dependencies
│   │   │   └── exceptions.py
│   │   └── services/             # Business logic
│   ├── alembic/                   # DB migrations
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/                   # API client (axios)
│   │   ├── components/           # Shared components
│   │   ├── pages/                # Page components
│   │   ├── context/              # Auth context + guards
│   │   ├── hooks/                # Custom hooks
│   │   ├── types/                # TypeScript types
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── .env.example
├── .gitignore
└── REBUILD_PLAN.md
```

---

## Database Schema (PostgreSQL)

### Tables to migrate from SQLite (16 tables)

| # | Table | Domain | Module |
|---|-------|--------|--------|
| 1 | `system_users` | Users + Roles + Permissions | Auth |
| 2 | `safes_wallets` | Wallet names | Wallets |
| 3 | `main_safe` | Transaction ledger | Wallets |
| 4 | `raw_materials` | Raw inventory | Inventory |
| 5 | `finished_goods` | Finished cup inventory | Inventory |
| 6 | `customers` | Customer list | Sales |
| 7 | `sales_orders` | Sales invoices | Sales |
| 8 | `sales_items` | Invoice line items | Sales |
| 9 | `suppliers` | Supplier list | Purchases |
| 10 | `purchase_orders` | Purchase invoices | Purchases |
| 11 | `purchase_items` | Purchase line items | Purchases |
| 12 | `production_reports` | Production records | Production |
| 13 | `expenses` | Operational expenses | Expenses |
| 14 | `customer_receipts` | Payment receipts | Finance |
| 15 | `employees` | Employee data | HR |
| 16 | `attendance` | Daily attendance | HR |

### Enhanced Fields (New Schema)

- All tables: add `created_at`, `updated_at`, `created_by` (audit trail)
- `system_users`: add `hashed_password`, `role` (enum), `permissions` (JSON array), `factory_ids` (JSON array), `is_active`, `last_login`
- All factory-scoped tables: add `factory_id` (FK) instead of `factory_name` text
- Add proper foreign keys with CASCADE rules

---

## Role & Permission System

### Roles (4 levels)

| Role | Scope | Can View Users | Can Edit Users |
|------|-------|---------------|---------------|
| `super_admin` | All factories | ✅ Yes | ✅ Yes |
| `factory_manager` | Assigned factory(ies) | ❌ No | ❌ No |
| `admin` | Assigned factory(ies) | ❌ No | ❌ No |
| `accountant` | Assigned factory(ies) | ❌ No | ❌ No |
| `production_supervisor` | Assigned factory(ies) | ❌ No | ❌ No |
| `sales_clerk` | Assigned factory(ies) | ❌ No | ❌ No |

### Individual Permissions

Each permission can be: `none`, `view`, `edit`

```
dashboard       - لوحة التحكم والتقارير
inventory       - المخزون (عرض / تعديل)
sales           - المبيعات (عرض / إضافة / تعديل / حذف)
purchases       - المشتريات (عرض / إضافة / تعديل / حذف)
production      - الإنتاج (عرض / تسجيل)
wallets         - الخزائن والمحافظ (عرض / تحويل / إدارة)
expenses        - المصاريف (عرض / تسجيل / حذف)
hr              - الموارد البشرية (عرض / إدارة)
contacts        - جهات الاتصال (عرض / إدارة)
bom_calculator  - حاسبة الكلف (عرض)
receipts        - السندات المالية (تسجيل)
users           - إدارة المستخدمين (admin only)
```

Default permission sets per role are defined in `core/permissions.py`.

---

## Phase Execution Plan

### Phase 0 — Project Scaffolding

**Backend Tasks:**
- [ ] Create `backend/` directory structure
- [ ] Initialize FastAPI app in `main.py`
- [ ] Set up `config.py` with pydantic-settings
- [ ] Set up `database.py` with SQLAlchemy async engine
- [ ] Create PostgreSQL database + run initial Alembic migration
- [ ] Set up CORS middleware
- [ ] Add health check endpoint `GET /api/health`
- [ ] Add `requirements.txt` with all dependencies
- [ ] Create `Dockerfile` and `docker-compose.yml`

**Frontend Tasks:**
- [ ] Initialize React + Vite + TypeScript project in `frontend/`
- [ ] Set up project structure (`pages/`, `components/`, `api/`, `context/`)
- [ ] Set up axios API client with interceptors
- [ ] Set up React Router (login page + protected routes skeleton)
- [ ] Create AuthContext (login state, token storage)
- [ ] Create basic layout (Sidebar + Header + Content area)
- [ ] Add loading screen and route guards

**Test:**
- [ ] Backend: `GET /api/health` returns `{"status": "ok"}`
- [ ] Frontend: React app renders login page
- [ ] Docker: `docker-compose up` starts both services

---

### Phase 1 — Auth & User Management

**Backend Tasks:**
- [ ] Create `User` model (SQLAlchemy) with `hashed_password`, `role`, `permissions`, `factory_ids`
- [ ] Create Pydantic schemas for auth (LoginRequest, TokenResponse, UserCreate, UserResponse)
- [ ] Implement `core/security.py`: bcrypt hashing + JWT create/verify + refresh tokens
- [ ] Implement `core/permissions.py`: RBAC dependency `require_permission(permission, level)`
- [ ] Build auth router:
  - `POST /api/auth/login` — returns access + refresh tokens
  - `POST /api/auth/refresh` — refreshes access token
  - `GET /api/auth/me` — returns current user info
- [ ] Build users router (super_admin only):
  - `GET /api/users` — list all users
  - `POST /api/users` — create user with role + permissions + factories
  - `PUT /api/users/{id}` — update user
  - `DELETE /api/users/{id}` — delete user
- [ ] Data migration: read `system_users` from SQLite, hash passwords, insert into PostgreSQL
- [ ] Alembic migration for users table

**Frontend Tasks:**
- [x] Login page (already exists in skeleton)
- [ ] **LoginPage.tsx** — Full login form with password input, error display, token storage
- [ ] AuthContext — store tokens, decode JWT for user info, auto-refresh
- [ ] Route guard — redirect to login if no token
- [ ] **UsersPage.tsx** — Full user management page:
  - Table: username, role, factory, permissions, last_login, status
  - Add User form: username, password, confirm password, role dropdown, factory selection (multi-select), permission checkboxes
  - Edit User: same form pre-filled
  - Delete User with confirmation
- [ ] **HubPage.tsx** — Factory selection screen (similar to current hub-container)
- [ ] **Logout** functionality

**Test:**
- [ ] Login with existing passwords works (e.g., "1234", "نجوم@2025")
- [ ] Wrong password shows error message
- [ ] Token refresh works after expiry
- [ ] Super admin can create/edit/delete users
- [ ] Role dropdown auto-fills permissions; can switch to custom mode
- [ ] Factory manager can only see their factory data
- [ ] Swagger `/docs` shows all auth endpoints

---

### Phase 2 — Wallets & Safes

**Backend Tasks:**
- [ ] Create `Wallet` and `SafeTransaction` models
- [ ] Build wallets router:
  - `GET /api/wallets` — list wallets
  - `POST /api/wallets` — create wallet
  - `DELETE /api/wallets/{id}` — delete wallet
  - `POST /api/wallets/transfer` — transfer between wallets + create transaction record
  - `GET /api/wallets/{id}/transactions` — transaction history
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **WalletsPage.tsx** — Full wallet management:
  - Wallet cards showing balance
  - Transfer form (from, to, amount, note)
  - Add wallet form
  - Transaction history table
  - Filter by date

**Test:**
- [ ] Wallets display with correct balances
- [ ] Transfer between wallets works
- [ ] Transaction history shows correctly

---

### Phase 3 — Inventory

**Backend Tasks:**
- [ ] Create `RawMaterial` and `FinishedGood` models (with `factory_id` FK)
- [ ] Build inventory router:
  - `GET /api/inventory` — raw + finished inventory per factory
  - `POST /api/inventory/raw_materials/manage` — add/edit/delete raw material
  - `POST /api/inventory/adjust` — adjust stock (increase/decrease)
  - `PUT /api/inventory/reorder-level` — set reorder alert level
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **InventoryPage.tsx** — Two tabs:
  - Raw Materials table (name, unit, stock, reorder level, status dot)
  - Finished Goods table (size, factory, stock, reorder level)
  - Adjust stock form
  - Manage materials form
  - Reorder level editor

**Test:**
- [ ] Inventory displays correctly per factory
- [ ] Adjust stock updates immediately
- [ ] Reorder level can be changed
- [ ] Factory scoping works

---

### Phase 4 — Sales

**Backend Tasks:**
- [ ] Create `Customer`, `SalesOrder`, `SalesItem` models
- [ ] Build sales router:
  - `GET /api/sales` — list sales (with date range filter)
  - `POST /api/sales` — create sale with multi-line items
  - `GET /api/sales/{id}` — sale details with items
  - `PUT /api/sales/{id}` — update sale (paid amount, date)
  - `DELETE /api/sales/{id}` — delete sale
  - `GET /api/sales/edit-list` — sales for editing with date range
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **SalesPage.tsx** — Full sales interface:
  - Invoice form: customer (searchable dropdown), driver, car, date
  - Dynamic items (add/remove rows): factory, cup size, quantity, price
  - Auto-calculate total
  - Paid amount + split payment (cash/credit)
  - Save + Print buttons
  - Invoice list with edit/delete/print actions
  - Edit mode: pull invoice back into form

**Test:**
- [ ] Create sales invoice with multiple items
- [ ] Total calculates correctly
- [ ] Print invoice opens new window
- [ ] Edit sale updates amount
- [ ] Delete sale removes it

---

### Phase 5 — Purchases

**Backend Tasks:**
- [ ] Create `Supplier`, `PurchaseOrder`, `PurchaseItem` models
- [ ] Build purchases router:
  - `GET /api/purchases` — list purchases (with date range)
  - `POST /api/purchases` — create purchase with multi-line items + fees
  - `GET /api/purchases/{id}` — purchase details
  - `PUT /api/purchases/{id}` — update (paid amount, date, wallet)
  - `DELETE /api/purchases/{id}` — delete purchase
  - `GET /api/purchases/edit-list` — purchases for editing
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **PurchasesPage.tsx** — Full purchases interface:
  - Invoice form: supplier (searchable), wallet, date
  - Dynamic items: factory destination, material, size, brand, qty, unit, price
  - Extra fees toggle (shipping, customs, transport, unloading)
  - Auto-calculate total
  - Split payment (across wallets)
  - Save + Print buttons
  - Purchase list with edit/delete/print actions
  - Currency selector (IQD/USD)

**Test:**
- [ ] Create purchase invoice with items
- [ ] Extra fees add to total
- [ ] Split payment across wallets works
- [ ] Edit/delete purchase works

---

### Phase 6 — Production

**Backend Tasks:**
- [ ] Create `ProductionReport` model
- [ ] Build production router:
  - `POST /api/production` — add production record (shift, size, brand, qty, waste)
  - `POST /api/production/bulk` — bulk add (Excel import)
  - `POST /api/production/import_excel_bulk` — process uploaded Excel file
  - `GET /api/production/list_by_period` — production records by date range
  - `PUT /api/production/{id}` — update production record
  - `DELETE /api/production/{id}` — delete production record
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **ProductionPage.tsx** — Full production interface:
  - Production form: date, factory, shift, items (size, brand, qty, waste)
  - Excel upload with file picker + processing
  - Production history table with date range filter
  - Edit/delete production records inline

**Test:**
- [ ] Add production record updates inventory
- [ ] Excel import works
- [ ] Edit/delete production works

---

### Phase 7 — Expenses

**Backend Tasks:**
- [ ] Create `Expense` model
- [ ] Build expenses router:
  - `POST /api/expenses` — add expense (amount, description, wallet, factory)
  - `GET /api/expenses` — list expenses (date range, factory filter)
  - `DELETE /api/expenses/{id}` — delete expense
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **ExpensesPage.tsx** — Full expenses interface:
  - Expense form: amount, description, category, wallet, factory
  - Expenses table with date range filter
  - Delete expense button

**Test:**
- [ ] Add expense deducts from wallet balance
- [ ] Expense list shows correctly
- [ ] Delete expense restores balance

---

### Phase 8 — HR & Payroll

**Backend Tasks:**
- [ ] Create `Employee` and `Attendance` models
- [ ] Build HR router:
  - `GET /api/hr/employees` — list employees
  - `POST /api/hr/employees` — add employee (name, job, daily rate, salary type)
  - `DELETE /api/hr/employees/{id}` — delete employee
  - `POST /api/hr/attendance` — save daily attendance
  - `GET /api/hr/payroll/{year}/{month}` — calculate monthly payroll
- [ ] Build payroll calculation service
- [ ] Data migration from SQLite

**Frontend Tasks:**
- [ ] **HRPage.tsx** — Full HR interface:
  - Employee management: add/delete employee form
  - Daily attendance: table with status (2/V/L/X/1), OT hours, advances
  - Payroll table: monthly view with days count, attendance breakdown, additions/deductions, net salary

**Test:**
- [ ] Add employee works
- [ ] Save attendance for multiple employees
- [ ] Payroll calculation matches legacy system

---

### Phase 9 — Reports & BOM Calculator

**Backend Tasks:**
- [ ] Build reports router:
  - `GET /api/reports/annual/{year}` — annual financial report (sales, purchases, expenses per factory, combined)
  - `GET /api/reports/statement` — customer/supplier statement (date range, filter)
  - `POST /api/reports/bom-calculate` — BOM calculation endpoint (raw costs, operational costs, totals)
- [ ] Build BOM calculator service
- [ ] Build statement generation service

**Frontend Tasks:**
- [ ] **DashboardPage.tsx** — Annual report dashboard:
  - Year selector (2025/2026)
  - Combined financial summary (sales, purchases, expenses, net)
  - Per-factory breakdown (Nojoom / Mina)
  - Sales table for selected year
  - Wallet balances display
  - Receipts summary
- [ ] **StatementPage.tsx** — Account statement:
  - Select customer/supplier + date range
  - Filter by material
  - Show statement with all transactions
- [ ] **BOMCalculatorPage.tsx** — Full BOM calculator:
  - Cup size selector
  - Material yield inputs
  - Raw material prices (IQD/USD toggle)
  - Shipping/customs costs per size
  - Operational costs (rent, salaries, misc)
  - Machine allocation
  - Real-time cost calculation per carton

**Test:**
- [ ] Annual report shows correct data
- [ ] Statement generates for any customer/supplier
- [ ] BOM calculator produces same results as legacy

---

### Phase 10 — Dashboard, Hub & Polish

**Backend Tasks:**
- [ ] Build dashboard router:
  - `GET /api/dashboard/summary` — quick stats for sidebar widgets
  - `GET /api/dashboard/alerts` — low stock alerts, overdue payments
- [ ] Final API audit: ensure all endpoints have proper permissions
- [ ] Add rate limiting to auth endpoints
- [ ] Add request logging middleware

**Frontend Tasks:**
- [ ] **DashboardPage.tsx** — Enhanced main dashboard:
  - Summary cards (total sales this month, pending invoices, low stock items)
  - Quick action buttons
  - Charts (optional, using recharts)
- [ ] **HubPage.tsx** — Factory selection hub (for super_admin)
- [ ] **Sidebar** — Finalized with all navigation items, role-based visibility
- [ ] **App.tsx** — Connect all pages with router
- [ ] Responsive design adjustments
- [ ] Loading states for all data fetches
- [ ] Error boundaries for each page

**Test:**
- [ ] Full workflow: Login → Factory selection → Navigate all pages
- [ ] Role-based visibility: different users see different menu items
- [ ] All CRUD operations work end-to-end
- [ ] No console errors

---

## API Endpoints Summary

| Method | Endpoint | Permission | Phase |
|--------|----------|-----------|-------|
| POST | `/api/auth/login` | Public | 1 |
| POST | `/api/auth/refresh` | Public (with refresh token) | 1 |
| GET | `/api/auth/me` | Authenticated | 1 |
| GET | `/api/users` | `users:view` | 1 |
| POST | `/api/users` | `users:edit` | 1 |
| PUT | `/api/users/{id}` | `users:edit` | 1 |
| DELETE | `/api/users/{id}` | `users:edit` | 1 |
| GET | `/api/wallets` | `wallets:view` | 2 |
| POST | `/api/wallets` | `wallets:edit` | 2 |
| DELETE | `/api/wallets/{id}` | `wallets:edit` | 2 |
| POST | `/api/wallets/transfer` | `wallets:edit` | 2 |
| GET | `/api/wallets/{id}/transactions` | `wallets:view` | 2 |
| GET | `/api/inventory` | `inventory:view` | 3 |
| POST | `/api/inventory/raw_materials/manage` | `inventory:edit` | 3 |
| POST | `/api/inventory/adjust` | `inventory:edit` | 3 |
| PUT | `/api/inventory/reorder-level` | `inventory:edit` | 3 |
| GET | `/api/sales` | `sales:view` | 4 |
| POST | `/api/sales` | `sales:edit` | 4 |
| GET | `/api/sales/{id}` | `sales:view` | 4 |
| PUT | `/api/sales/{id}` | `sales:edit` | 4 |
| DELETE | `/api/sales/{id}` | `sales:edit` | 4 |
| GET | `/api/purchases` | `purchases:view` | 5 |
| POST | `/api/purchases` | `purchases:edit` | 5 |
| GET | `/api/purchases/{id}` | `purchases:view` | 5 |
| PUT | `/api/purchases/{id}` | `purchases:edit` | 5 |
| DELETE | `/api/purchases/{id}` | `purchases:edit` | 5 |
| POST | `/api/production` | `production:edit` | 6 |
| POST | `/api/production/bulk` | `production:edit` | 6 |
| GET | `/api/production/list_by_period` | `production:view` | 6 |
| PUT | `/api/production/{id}` | `production:edit` | 6 |
| DELETE | `/api/production/{id}` | `production:edit` | 6 |
| POST | `/api/expenses` | `expenses:edit` | 7 |
| GET | `/api/expenses` | `expenses:view` | 7 |
| DELETE | `/api/expenses/{id}` | `expenses:edit` | 7 |
| GET | `/api/hr/employees` | `hr:view` | 8 |
| POST | `/api/hr/employees` | `hr:edit` | 8 |
| DELETE | `/api/hr/employees/{id}` | `hr:edit` | 8 |
| POST | `/api/hr/attendance` | `hr:edit` | 8 |
| GET | `/api/hr/payroll/{year}/{month}` | `hr:view` | 8 |
| GET | `/api/reports/annual/{year}` | `dashboard:view` | 9 |
| GET | `/api/reports/statement` | `dashboard:view` | 9 |
| POST | `/api/reports/bom-calculate` | `bom_calculator:view` | 9 |
| GET | `/api/contacts` | `contacts:view` | 4/5 |
| POST | `/api/contacts` | `contacts:edit` | 4/5 |
| POST | `/api/accounts/customer/receipt` | `receipts:edit` | 4/5 |

---

## React Component Tree

```
App
├── AuthProvider (context)
├── LoginPage
├── HubPage (factory selection)
└── ProtectedLayout
    ├── Sidebar (role-based menu)
    └── ContentArea
        ├── DashboardPage
        ├── UsersPage
        ├── WalletsPage
        ├── InventoryPage
        ├── SalesPage
        ├── PurchasesPage
        ├── ProductionPage
        ├── ExpensesPage
        ├── HRPage
        ├── StatementPage
        └── BOMCalculatorPage
```

### Shared Components

| Component | Usage |
|-----------|-------|
| `DataTable` | Reusable table with sorting, filtering |
| `FormInput` | Styled input with label |
| `FormSelect` | Styled select dropdown |
| `Modal` | Confirmation dialogs |
| `LoadingSpinner` | Loading state |
| `ErrorBoundary` | Error handling |
| `SplitPayment` | Split payment widget (wallets) |
| `InvoicePrint` | Print invoice template |
| `SearchableSelect` | Autocomplete dropdown |

---

## Testing Checklist (Per Phase)

After each phase, verify:

- [ ] Backend API returns correct responses (test via Swagger UI `/docs`)
- [ ] Frontend page renders without console errors
- [ ] All CRUD operations work (create, read, update, delete)
- [ ] Factory scoping works (users see only their factory data)
- [ ] Role permissions work (users can't access unauthorized features)
- [ ] Data persists after page refresh
- [ ] Error states show user-friendly messages
- [ ] Arabic/RTL layout is correct

---

## Data Migration Strategy

1. Keep the existing `factory_erp_iraq.db` untouched
2. Create a migration script `backend/scripts/migrate_from_sqlite.py`
3. Script reads all 16 tables from SQLite
4. Transforms data: hash passwords, convert factory names to factory IDs, add timestamps
5. Writes to PostgreSQL via SQLAlchemy
6. Verify row counts match between old and new databases

---

## Environment Variables

```env
# .env.example
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/factory_erp
SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
CORS_ORIGINS=http://localhost:5173
ENVIRONMENT=development
```

---

## Notes

- Each backend module is independently testable via Swagger UI before React is built
- React pages are built immediately after their corresponding API is complete
- All existing data from SQLite is preserved through migration
- The legacy `reports_app.py` remains untouched until full parity is confirmed
- Permission system is designed to be backwards-compatible with existing role names
