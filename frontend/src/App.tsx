import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { SDKProvider } from './contexts/SDKContext';
import ProductPage from './components/ProductPage';
import Dashboard from './components/Dashboard';
import AnalyticsPage from './components/AnalyticsPage';
import CartPage from './components/CartPage';
import CheckoutPage from './components/CheckoutPage';
import './App.css';

function App() {
  return (
    <SDKProvider>
      <Router>
        <div className="App">
          <header className="App-header">
            <h1>A/B Testing Engine Demo</h1>
          </header>
          <main>
            <Routes>
              <Route
                path="/"
                element={<ProductPage />}
              />
              <Route
                path="/dashboard"
                element={<Dashboard />}
              />
              <Route
                path="/analytics"
                element={<AnalyticsPage />}
              />
              <Route
                path="/cart"
                element={<CartPage />}
              />
              <Route
                path="/checkout"
                element={<CheckoutPage />}
              />
            </Routes>
          </main>
        </div>
      </Router>
    </SDKProvider>
  );
}

export default App;