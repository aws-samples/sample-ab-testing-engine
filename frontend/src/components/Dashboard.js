import { jsx as _jsx, jsxs as _jsxs, Fragment as _Fragment } from "react/jsx-runtime";
import { useState, useEffect } from 'react';
import { useSDK } from '../contexts/SDKContext';
const Dashboard = () => {
    const { isInitialized, sdk, currentVariant } = useSDK();
    const [experiments, setExperiments] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedExperiment, setSelectedExperiment] = useState('');
    useEffect(() => {
        if (isInitialized) {
            sdk.trackPageVisit(window.location.href, currentVariant?.experimentId);
        }
        fetchExperiments();
    }, [isInitialized, sdk, currentVariant]);
    const fetchExperiments = async () => {
        try {
            const response = await fetch(`${process.env.REACT_APP_API_ENDPOINT}/api/v1/experiments`);
            if (response.ok) {
                const data = await response.json();
                setExperiments(data.experiments || []);
                if (data.experiments?.length > 0) {
                    setSelectedExperiment(data.experiments[0].experiment_id);
                }
            }
        }
        catch (error) {
            console.error('Failed to fetch experiments:', error);
        }
        finally {
            setLoading(false);
        }
    };
    const updatePerformance = async (experimentId) => {
        try {
            await fetch(`${process.env.REACT_APP_API_ENDPOINT}/api/v1/experiments/${experimentId}/update-performance`);
            fetchExperiments();
        }
        catch (error) {
            console.error('Failed to update performance:', error);
        }
    };
    const selectedExp = experiments.find((exp) => exp.experiment_id === selectedExperiment);
    if (loading) {
        return _jsx("div", { style: { padding: '20px' }, children: "Loading dashboard..." });
    }
    return (_jsxs("div", { style: { padding: '20px', maxWidth: '1200px', margin: '0 auto' }, children: [_jsx("h2", { children: "A/B Testing Dashboard" }), experiments.length === 0 ? (_jsxs("div", { style: {
                    textAlign: 'center',
                    padding: '40px',
                    backgroundColor: '#f8f9fa',
                    borderRadius: '8px',
                }, children: [_jsx("h3", { children: "No Experiments Found" }), _jsx("p", { children: "Create your first experiment to see analytics here." })] })) : (_jsxs(_Fragment, { children: [_jsxs("div", { style: { marginBottom: '20px' }, children: [_jsx("label", { style: { marginRight: '10px', fontWeight: 'bold' }, children: "Select Experiment:" }), _jsx("select", { value: selectedExperiment, onChange: (e) => setSelectedExperiment(e.target.value), style: {
                                    padding: '8px',
                                    borderRadius: '4px',
                                    border: '1px solid #ddd',
                                }, children: experiments.map((exp) => (_jsxs("option", { value: exp.experiment_id, children: [exp.name, " (", exp.status, ")"] }, exp.experiment_id))) }), _jsx("button", { onClick: () => updatePerformance(selectedExperiment), style: {
                                    marginLeft: '10px',
                                    padding: '8px 15px',
                                    backgroundColor: '#007bff',
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '4px',
                                    cursor: 'pointer',
                                }, children: "Refresh Data" })] }), selectedExp && (_jsx("div", { style: {
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                            gap: '20px',
                        }, children: selectedExp.variants.map((variant) => (_jsxs("div", { style: {
                                padding: '20px',
                                backgroundColor: '#f8f9fa',
                                borderRadius: '8px',
                                border: '1px solid #ddd',
                            }, children: [_jsxs("h3", { children: ["Variant ", variant.variant_id] }), _jsxs("p", { children: [_jsx("strong", { children: "Name:" }), " ", variant.name] }), _jsxs("div", { style: {
                                        display: 'grid',
                                        gridTemplateColumns: '1fr 1fr',
                                        gap: '10px',
                                        marginTop: '15px',
                                    }, children: [_jsxs("div", { style: {
                                                textAlign: 'center',
                                                padding: '10px',
                                                backgroundColor: 'white',
                                                borderRadius: '4px',
                                            }, children: [_jsx("div", { style: {
                                                        fontSize: '24px',
                                                        fontWeight: 'bold',
                                                        color: '#007bff',
                                                    }, children: variant.impressions }), _jsx("div", { style: { fontSize: '12px', color: '#666' }, children: "Impressions" })] }), _jsxs("div", { style: {
                                                textAlign: 'center',
                                                padding: '10px',
                                                backgroundColor: 'white',
                                                borderRadius: '4px',
                                            }, children: [_jsx("div", { style: {
                                                        fontSize: '24px',
                                                        fontWeight: 'bold',
                                                        color: '#28a745',
                                                    }, children: variant.clicks }), _jsx("div", { style: { fontSize: '12px', color: '#666' }, children: "Clicks" })] }), _jsxs("div", { style: {
                                                textAlign: 'center',
                                                padding: '10px',
                                                backgroundColor: 'white',
                                                borderRadius: '4px',
                                            }, children: [_jsx("div", { style: {
                                                        fontSize: '24px',
                                                        fontWeight: 'bold',
                                                        color: '#dc3545',
                                                    }, children: variant.conversions }), _jsx("div", { style: { fontSize: '12px', color: '#666' }, children: "Conversions" })] }), _jsxs("div", { style: {
                                                textAlign: 'center',
                                                padding: '10px',
                                                backgroundColor: 'white',
                                                borderRadius: '4px',
                                            }, children: [_jsxs("div", { style: {
                                                        fontSize: '24px',
                                                        fontWeight: 'bold',
                                                        color: '#ffc107',
                                                    }, children: [(variant.conversion_rate * 100).toFixed(2), "%"] }), _jsx("div", { style: { fontSize: '12px', color: '#666' }, children: "Conv. Rate" })] })] })] }, variant.variant_id))) })), _jsxs("div", { style: {
                            marginTop: '30px',
                            padding: '20px',
                            backgroundColor: '#e9ecef',
                            borderRadius: '8px',
                        }, children: [_jsx("h3", { children: "Quick Actions" }), _jsxs("div", { style: { display: 'flex', gap: '10px', flexWrap: 'wrap' }, children: [_jsx("button", { onClick: () => (window.location.href = '/'), style: {
                                            padding: '10px 20px',
                                            backgroundColor: '#28a745',
                                            color: 'white',
                                            border: 'none',
                                            borderRadius: '4px',
                                            cursor: 'pointer',
                                        }, children: "View Live Experiment" }), _jsx("button", { onClick: () => (window.location.href = '/analytics'), style: {
                                            padding: '10px 20px',
                                            backgroundColor: '#17a2b8',
                                            color: 'white',
                                            border: 'none',
                                            borderRadius: '4px',
                                            cursor: 'pointer',
                                        }, children: "Detailed Analytics" })] })] })] }))] }));
};
export default Dashboard;
