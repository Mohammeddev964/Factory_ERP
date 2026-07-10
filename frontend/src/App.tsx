import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { FactoryProvider } from "./context/FactoryContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { Layout } from "./components/Layout";
import { LoginPage } from "./pages/LoginPage";
import { HubPage } from "./pages/HubPage";
import { DashboardPage } from "./pages/DashboardPage";
import { UsersPage } from "./pages/UsersPage";
import { WalletsPage } from "./pages/WalletsPage";
import { InventoryPage } from "./pages/InventoryPage";
import { SalesPage } from "./pages/SalesPage";
import { PurchasesPage } from "./pages/PurchasesPage";
import { ProductionPage } from "./pages/ProductionPage";
import { ExpensesPage } from "./pages/ExpensesPage";
import { HRPage } from "./pages/HRPage";
import { StatementPage } from "./pages/StatementPage";
import { BOMCalculatorPage } from "./pages/BOMCalculatorPage";
import { ReceiptsPage } from "./pages/ReceiptsPage";
import { AccountsPage } from "./pages/AccountsPage";
import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <FactoryProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              element={
                <ProtectedRoute>
                  <Layout />
                </ProtectedRoute>
              }
            >
              <Route path="/hub" element={<HubPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/wallets" element={<WalletsPage />} />
              <Route path="/inventory" element={<InventoryPage />} />
              <Route path="/sales" element={<SalesPage />} />
              <Route path="/purchases" element={<PurchasesPage />} />
              <Route path="/production" element={<ProductionPage />} />
              <Route path="/expenses" element={<ExpensesPage />} />
              <Route path="/hr" element={<HRPage />} />
              <Route path="/statement" element={<StatementPage />} />
              <Route path="/bom" element={<BOMCalculatorPage />} />
              <Route path="/receipts" element={<ReceiptsPage />} />
              <Route path="/accounts" element={<AccountsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </FactoryProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
