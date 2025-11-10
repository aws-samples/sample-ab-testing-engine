import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { SDKProvider } from './contexts/SDKContext';
import ProductPage from './components/ProductPage';
import Dashboard from './components/Dashboard';
import AnalyticsPage from './components/AnalyticsPage';
import CartPage from './components/CartPage';
import CheckoutPage from './components/CheckoutPage';
import './App.css';
function App() {
    return (_jsx(SDKProvider, { children: _jsx(Router, { children: _jsxs("div", { className: "App", children: [_jsx("header", { className: "App-header", children: _jsx("h1", { children: "A/B Testing Engine Demo" }) }), _jsx("main", { children: _jsxs(Routes, { children: [_jsx(Route, { path: "/", element: _jsx(ProductPage, {}) }), _jsx(Route, { path: "/dashboard", element: _jsx(Dashboard, {}) }), _jsx(Route, { path: "/analytics", element: _jsx(AnalyticsPage, {}) }), _jsx(Route, { path: "/cart", element: _jsx(CartPage, {}) }), _jsx(Route, { path: "/checkout", element: _jsx(CheckoutPage, {}) })] }) })] }) }) }));
}
export default App;
