# Factory ERP - Comprehensive Code Assessment & Review Report

## 1. Executive Summary
The `Factory_ERP` codebase is currently undergoing a structural migration to a modern tech stack (FastAPI + React). While the architectural foundation (SQLAlchemy, async queries, JWT auth) is highly suitable for scalability and performance, the implementation contains several **critical security vulnerabilities**, **financial logic omissions**, and **data integrity flaws** that must be addressed before any production deployment. 

**Total Issues Found:**
- **Critical:** 4
- **Major:** 2
- **Minor:** 2

Overall Stability: **Unstable for Production**. The application is vulnerable to immediate data loss upon restart, unauthorized super-admin access, session hijacking due to a flawed login algorithm, and severe financial discrepancies in sales reporting. 

---

## 2. Code Review & Defect Log

### 1. Data Loss on Application Startup
- **File Name & Location:** `backend/app/main.py` (Lines 20-22)
- **Issue Severity:** **Critical**
- **Description:** Unconditional execution of `Base.metadata.drop_all` during the `lifespan` context manager initialization.
- **Impact:** Every time the backend server restarts (e.g., deployment, crash recovery), the entire database schema is dropped. This will cause total and irreversible data loss in production.

### 2. Login Mechanism Ignores Username
- **File Name & Location:** `backend/app/routers/auth.py` (Lines 64-87) & `frontend/src/api/auth.ts` (Lines 3-5)
- **Issue Severity:** **Critical**
- **Description:** The `login` endpoint retrieves all users from the database and iteratively compares the provided password against `user.hashed_password`. It completely disregards the `username`. In the frontend, the `LoginRequest` interface only transmits a `password`.
- **Impact:** If multiple users share the same password (e.g., "1234"), the system will always log the user into the *first* account returned by the database that matches the password. This leads to accidental session hijacking and severe unauthorized data access.

### 3. Hardcoded Super Admin Backdoor
- **File Name & Location:** `backend/app/routers/auth.py` (Line 22 & 27-42)
- **Issue Severity:** **Critical**
- **Description:** A hardcoded `SECRET_PASSWORD` (`"740241ASD"`) allows an individual to bypass standard authentication checks and log in directly as `المدير الأساسي` (Super Admin). It will even create the super admin user maliciously if it doesn't exist.
- **Impact:** Complete system compromise. A malicious actor with access to the source code (or an ex-employee) can silently regain full administrative access to the ERP.

### 4. Sales Revenue Not Registered in Wallets
- **File Name & Location:** `backend/app/routers/sales.py` (`create_sale` and `delete_sale` functions)
- **Issue Severity:** **Critical**
- **Description:** Unlike the `purchases` module, when a sale is recorded with an `amount_paid_iqd`, the logic does not credit any `Wallet` or create a `SafeTransaction` of type `"In"`. Similarly, `delete_sale` does not restore or refund cash.
- **Impact:** The system will fail to track incoming cash from sales. Wallet balances will remain stagnant despite massive sales, resulting in broken financial reports and unaccounted cash.

### 5. Role Permissions Fallback Logic Flaw
- **File Name & Location:** `backend/app/core/permissions.py` (Lines 127-145)
- **Issue Severity:** **Major**
- **Description:** The `require_permission` dependency defaults a user's permission to `"none"` if their custom permissions JSON is empty for a specific module. It fails to fall back to the default `ROLE_PERMISSIONS` dictionary.
- **Impact:** Standard users (like `factory_manager` or `admin`) who are created without an explicitly detailed permissions JSON will be locked out of the entire application, as the system ignores their default role capabilities.

### 6. Missing Wallet Identifier in Sales API
- **File Name & Location:** `backend/app/routers/sales.py` (Line 22 `SaleCreate` schema)
- **Issue Severity:** **Major**
- **Description:** The `SaleCreate` Pydantic model does not accept a `wallet` field.
- **Impact:** Even if the logic is fixed to record cash, the frontend has no way of specifying which safe/wallet the customer's payment was deposited into.

### 7. Hardcoded Currency Exchange Rate
- **File Name & Location:** `backend/app/routers/purchases.py` (Line 126)
- **Issue Severity:** **Minor**
- **Description:** The USD to IQD exchange rate is hardcoded as `1500` during purchase calculations.
- **Impact:** Financial reporting inaccuracies when market exchange rates fluctuate.

---

## 3. Recommended Fixes & Optimized Code

### Fix 1: Prevent Data Loss on Startup
**File:** `backend/app/main.py`
Remove `drop_all` in the lifespan event. In production, database schemas should be strictly managed by Alembic migrations.
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        # DO NOT drop tables. Only create missing ones.
        # await conn.run_sync(Base.metadata.drop_all) <- Remove this line
        await conn.run_sync(Base.metadata.create_all)
```

### Fix 2 & 3: Secure the Authentication Flow
**File:** `frontend/src/api/auth.ts` and `backend/app/routers/auth.py`
Require a `username` in the frontend API request, remove the backdoor, and explicitly query the database by username.
```python
# In backend/app/routers/auth.py
class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/login", response_model=LoginResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    # 1. Remove the SECRET_PASSWORD logic entirely.
    
    # 2. Query user specifically by username
    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    # 3. Verify existence and password
    if not user or not verify_password(data.password, user.hashed_password):
        raise UnauthorizedException("اسم المستخدم أو الرمز السري غير صحيح ❌")

    access_token = create_access_token({
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "permissions": user.permissions,
        "factory_ids": user.factory_ids,
    })
    refresh_token = create_refresh_token({"sub": user.id})

    return LoginResponse(access_token=access_token, refresh_token=refresh_token, user={...})
```

### Fix 4 & 6: Connect Sales to Wallets
**File:** `backend/app/routers/sales.py`
First, add `wallet: str` to `SaleCreate` model. Then, add the following logic inside `create_sale` to increment the company's cash balance:
```python
    # Record wallet cash inflow
    if data.wallet and data.amount_paid_iqd > 0:
        wallet = await db.execute(select(Wallet).where(Wallet.name == data.wallet))
        if wallet.scalar_one_or_none():
            from app.routers.wallets import get_wallet_balance
            balance = await get_wallet_balance(db, data.wallet)
            txn = SafeTransaction(
                type="In",
                amount=data.amount_paid_iqd,
                description=f"مبيعات: {data.customer_name}",
                user_name=current_user.get("username", "system"),
                current_balance=balance + data.amount_paid_iqd,
                destination=data.customer_name,
                wallet_name=data.wallet,
            )
            db.add(txn)
```

### Fix 5: Restore Role-Based Default Permissions
**File:** `backend/app/core/permissions.py`
Modify `permission_checker` to fallback to default role permissions when a custom override isn't explicitly defined.
```python
        # Fallback to default role permissions
        default_role_perms = ROLE_PERMISSIONS.get(user_role, {})
        
        # Check user's specific JSON overrides first, if none exist, grab the default
        user_level = user_permissions.get(permission)
        if user_level is None:
            user_level = default_role_perms.get(permission, "none")
            
        levels = {"none": 0, "view": 1, "edit": 2}
```

---

## 4. Performance & Best Practices Suggestions

1. **Database Indexing:** 
   Ensure that foreign key columns (like `wallet_name`, `sale_id`, `purchase_id`) and commonly queried metrics like `created_at` are appropriately indexed in SQLAlchemy to avoid sequential table scans as the ERP data grows.

2. **Environment Variable Enforcement:**
   In `backend/app/config.py`, default values are heavily relied upon (e.g., `secret_key: str = "change-me-in-production"`). Enforce these to strictly throw errors if not present in the `.env` file during production deployment to prevent accidental security breaches.

3. **Dynamic Exchange Rates:**
   Avoid hardcoding currency rates (`1500`). Add an `exchange_rate` column to your request payload or fetch it dynamically from a settings table.

4. **Input Sanitization & Implicit Constraints:**
   Ensure negative numbers cannot be processed in endpoints that adjust inventory or handle money (e.g., using `pydantic` fields like `Field(ge=0)`). A user posting a negative sale amount could maliciously drain the company wallet.

5. **API Rate Limiting:**
   Implement a rate-limiter middleware on the `/api/auth/login` endpoint to mitigate brute-force attacks against the authentication layer.

6. **Cursor-Based Pagination:**
   The queries currently use `.limit(500)`. As the factory scales, this will silently hide older invoices. Implement true offset/limit pagination or cursor-based pagination.
