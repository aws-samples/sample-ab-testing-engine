import React, { useState, useEffect } from 'react';

interface PerformanceAnalysis {
  experiment_id: string;
  analysis: {
    winning_variant?: string;
    statistical_significance?: boolean;
    confidence_level?: number;
    key_insights?: string[];
    recommendations?: string[];
    suggested_variants?: Array<{
      description: string;
      rationale: string;
    }>;
    next_actions?: string[];
  };
  timestamp: number;
}

const AnalyticsPage: React.FC = () => {
  const [analysis, setAnalysis] = useState<PerformanceAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyzePerformance = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `${process.env.REACT_APP_API_ENDPOINT}/api/v1/analyze-performance?experiment_id=${process.env.REACT_APP_EXPERIMENT_ID}`,
        {
          method: 'GET',
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setAnalysis(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to analyze performance'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    analyzePerformance();
  }, []);

  if (loading) {
    return (
      <div className="analytics-page">
        <h2>Performance Analysis</h2>
        <div className="loading">Analyzing experiment performance...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analytics-page">
        <h2>Performance Analysis</h2>
        <div className="error">Error: {error}</div>
        <button onClick={analyzePerformance}>Retry Analysis</button>
      </div>
    );
  }

  return (
    <div className="analytics-page">
      <h2>Performance Analysis</h2>

      {analysis && (
        <div className="analysis-results">
          <div className="experiment-info">
            <h3>Experiment: {analysis.experiment_id}</h3>
            <p>
              Analysis generated:{' '}
              {new Date(analysis.timestamp * 1000).toLocaleString()}
            </p>
          </div>

          {analysis.analysis.winning_variant && (
            <div className="winning-variant">
              <h4>🏆 Winning Variant: {analysis.analysis.winning_variant}</h4>
              <p>
                Statistical Significance:{' '}
                {analysis.analysis.statistical_significance
                  ? '✅ Yes'
                  : '❌ No'}
              </p>
              {analysis.analysis.confidence_level && (
                <p>
                  Confidence Level:{' '}
                  {(analysis.analysis.confidence_level * 100).toFixed(1)}%
                </p>
              )}
            </div>
          )}

          {analysis.analysis.key_insights &&
            analysis.analysis.key_insights.length > 0 && (
              <div className="insights">
                <h4>📊 Key Insights</h4>
                <ul>
                  {analysis.analysis.key_insights.map((insight, index) => (
                    <li key={index}>{insight}</li>
                  ))}
                </ul>
              </div>
            )}

          {analysis.analysis.recommendations &&
            analysis.analysis.recommendations.length > 0 && (
              <div className="recommendations">
                <h4>💡 Recommendations</h4>
                <ul>
                  {analysis.analysis.recommendations.map((rec, index) => (
                    <li key={index}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}

          {analysis.analysis.suggested_variants &&
            analysis.analysis.suggested_variants.length > 0 && (
              <div className="suggested-variants">
                <h4>🚀 Suggested New Variants</h4>
                {analysis.analysis.suggested_variants.map((variant, index) => (
                  <div
                    key={index}
                    className="variant-suggestion"
                  >
                    <strong>{variant.description}</strong>
                    <p>{variant.rationale}</p>
                  </div>
                ))}
              </div>
            )}

          {analysis.analysis.next_actions &&
            analysis.analysis.next_actions.length > 0 && (
              <div className="next-actions">
                <h4>⚡ Next Actions</h4>
                <ul>
                  {analysis.analysis.next_actions.map((action, index) => (
                    <li key={index}>{action}</li>
                  ))}
                </ul>
              </div>
            )}

          <button
            onClick={analyzePerformance}
            className="refresh-btn"
          >
            🔄 Refresh Analysis
          </button>
        </div>
      )}

      <style>{`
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
      `}</style>
    </div>
  );
};

export default AnalyticsPage;
