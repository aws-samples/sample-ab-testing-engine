import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useState, useEffect } from 'react';
const AnalyticsPage = () => {
    const [analysis, setAnalysis] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const analyzePerformance = async () => {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch(`${process.env.REACT_APP_API_ENDPOINT}/api/v1/analyze-performance?experiment_id=${process.env.REACT_APP_EXPERIMENT_ID}`, {
                method: 'GET',
            });
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            setAnalysis(data);
        }
        catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to analyze performance');
        }
        finally {
            setLoading(false);
        }
    };
    useEffect(() => {
        analyzePerformance();
    }, []);
    if (loading) {
        return (_jsxs("div", { className: "analytics-page", children: [_jsx("h2", { children: "Performance Analysis" }), _jsx("div", { className: "loading", children: "Analyzing experiment performance..." })] }));
    }
    if (error) {
        return (_jsxs("div", { className: "analytics-page", children: [_jsx("h2", { children: "Performance Analysis" }), _jsxs("div", { className: "error", children: ["Error: ", error] }), _jsx("button", { onClick: analyzePerformance, children: "Retry Analysis" })] }));
    }
    return (_jsxs("div", { className: "analytics-page", children: [_jsx("h2", { children: "Performance Analysis" }), analysis && (_jsxs("div", { className: "analysis-results", children: [_jsxs("div", { className: "experiment-info", children: [_jsxs("h3", { children: ["Experiment: ", analysis.experiment_id] }), _jsxs("p", { children: ["Analysis generated:", ' ', new Date(analysis.timestamp * 1000).toLocaleString()] })] }), analysis.analysis.winning_variant && (_jsxs("div", { className: "winning-variant", children: [_jsxs("h4", { children: ["\uD83C\uDFC6 Winning Variant: ", analysis.analysis.winning_variant] }), _jsxs("p", { children: ["Statistical Significance:", ' ', analysis.analysis.statistical_significance
                                        ? '✅ Yes'
                                        : '❌ No'] }), analysis.analysis.confidence_level && (_jsxs("p", { children: ["Confidence Level:", ' ', (analysis.analysis.confidence_level * 100).toFixed(1), "%"] }))] })), analysis.analysis.key_insights &&
                        analysis.analysis.key_insights.length > 0 && (_jsxs("div", { className: "insights", children: [_jsx("h4", { children: "\uD83D\uDCCA Key Insights" }), _jsx("ul", { children: analysis.analysis.key_insights.map((insight, index) => (_jsx("li", { children: insight }, index))) })] })), analysis.analysis.recommendations &&
                        analysis.analysis.recommendations.length > 0 && (_jsxs("div", { className: "recommendations", children: [_jsx("h4", { children: "\uD83D\uDCA1 Recommendations" }), _jsx("ul", { children: analysis.analysis.recommendations.map((rec, index) => (_jsx("li", { children: rec }, index))) })] })), analysis.analysis.suggested_variants &&
                        analysis.analysis.suggested_variants.length > 0 && (_jsxs("div", { className: "suggested-variants", children: [_jsx("h4", { children: "\uD83D\uDE80 Suggested New Variants" }), analysis.analysis.suggested_variants.map((variant, index) => (_jsxs("div", { className: "variant-suggestion", children: [_jsx("strong", { children: variant.description }), _jsx("p", { children: variant.rationale })] }, index)))] })), analysis.analysis.next_actions &&
                        analysis.analysis.next_actions.length > 0 && (_jsxs("div", { className: "next-actions", children: [_jsx("h4", { children: "\u26A1 Next Actions" }), _jsx("ul", { children: analysis.analysis.next_actions.map((action, index) => (_jsx("li", { children: action }, index))) })] })), _jsx("button", { onClick: analyzePerformance, className: "refresh-btn", children: "\uD83D\uDD04 Refresh Analysis" })] })), _jsx("style", { children: `
        .analytics-page {
          max-width: 800px;
          margin: 0 auto;
          padding: 20px;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        .loading, .error {
          text-align: center;
          padding: 40px;
          font-size: 18px;
        }

        .error {
          color: #dc3545;
        }

        .analysis-results {
          background: #f8f9fa;
          border-radius: 8px;
          padding: 20px;
        }

        .experiment-info {
          border-bottom: 1px solid #dee2e6;
          padding-bottom: 15px;
          margin-bottom: 20px;
        }

        .winning-variant {
          background: #d4edda;
          border: 1px solid #c3e6cb;
          border-radius: 6px;
          padding: 15px;
          margin-bottom: 20px;
        }

        .insights, .recommendations, .suggested-variants, .next-actions {
          margin-bottom: 20px;
        }

        .insights h4, .recommendations h4, .suggested-variants h4, .next-actions h4 {
          color: #495057;
          margin-bottom: 10px;
        }

        .insights ul, .recommendations ul, .next-actions ul {
          padding-left: 20px;
        }

        .insights li, .recommendations li, .next-actions li {
          margin-bottom: 8px;
          line-height: 1.5;
        }

        .variant-suggestion {
          background: #fff;
          border: 1px solid #dee2e6;
          border-radius: 4px;
          padding: 12px;
          margin-bottom: 10px;
        }

        .variant-suggestion strong {
          color: #007bff;
        }

        .variant-suggestion p {
          margin: 5px 0 0 0;
          color: #6c757d;
        }

        .refresh-btn {
          background: #007bff;
          color: white;
          border: none;
          padding: 10px 20px;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
        }

        .refresh-btn:hover {
          background: #0056b3;
        }

        button {
          background: #6c757d;
          color: white;
          border: none;
          padding: 10px 20px;
          border-radius: 4px;
          cursor: pointer;
          margin-top: 10px;
        }

        button:hover {
          background: #545b62;
        }
      ` })] }));
};
export default AnalyticsPage;
