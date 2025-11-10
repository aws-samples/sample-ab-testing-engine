import React, { useState, useEffect } from 'react';
import { useSDK } from '../contexts/SDKContext';

interface ExperimentData {
  experiment_id: string;
  name: string;
  status: string;
  variants: Array<{
    variant_id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    conversion_rate: number;
  }>;
}

const Dashboard: React.FC = () => {
  const { isInitialized, sdk, currentVariant } = useSDK();
  const [experiments, setExperiments] = useState<ExperimentData[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedExperiment, setSelectedExperiment] = useState<string>('');

  useEffect(() => {
    if (isInitialized) {
      sdk.trackPageVisit(window.location.href, currentVariant?.experimentId);
    }
    fetchExperiments();
  }, [isInitialized, sdk, currentVariant]);

  const fetchExperiments = async () => {
    try {
      const response = await fetch(
        `${process.env.REACT_APP_API_ENDPOINT}/api/v1/experiments`
      );
      if (response.ok) {
        const data = await response.json();
        setExperiments(data.experiments || []);
        if (data.experiments?.length > 0) {
          setSelectedExperiment(data.experiments[0].experiment_id);
        }
      }
    } catch (error) {
      console.error('Failed to fetch experiments:', error);
    } finally {
      setLoading(false);
    }
  };

  const updatePerformance = async (experimentId: string) => {
    try {
      await fetch(
        `${process.env.REACT_APP_API_ENDPOINT}/api/v1/experiments/${experimentId}/update-performance`
      );
      fetchExperiments();
    } catch (error) {
      console.error('Failed to update performance:', error);
    }
  };

  const selectedExp = experiments.find(
    (exp) => exp.experiment_id === selectedExperiment
  );

  if (loading) {
    return <div style={{ padding: '20px' }}>Loading dashboard...</div>;
  }

  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto' }}>
      <h2>A/B Testing Dashboard</h2>

      {experiments.length === 0 ? (
        <div
          style={{
            textAlign: 'center',
            padding: '40px',
            backgroundColor: '#f8f9fa',
            borderRadius: '8px',
          }}
        >
          <h3>No Experiments Found</h3>
          <p>Create your first experiment to see analytics here.</p>
        </div>
      ) : (
        <>
          <div style={{ marginBottom: '20px' }}>
            <label style={{ marginRight: '10px', fontWeight: 'bold' }}>
              Select Experiment:
            </label>
            <select
              value={selectedExperiment}
              onChange={(e) => setSelectedExperiment(e.target.value)}
              style={{
                padding: '8px',
                borderRadius: '4px',
                border: '1px solid #ddd',
              }}
            >
              {experiments.map((exp) => (
                <option
                  key={exp.experiment_id}
                  value={exp.experiment_id}
                >
                  {exp.name} ({exp.status})
                </option>
              ))}
            </select>
            <button
              onClick={() => updatePerformance(selectedExperiment)}
              style={{
                marginLeft: '10px',
                padding: '8px 15px',
                backgroundColor: '#007bff',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              Refresh Data
            </button>
          </div>

          {selectedExp && (
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                gap: '20px',
              }}
            >
              {selectedExp.variants.map((variant) => (
                <div
                  key={variant.variant_id}
                  style={{
                    padding: '20px',
                    backgroundColor: '#f8f9fa',
                    borderRadius: '8px',
                    border: '1px solid #ddd',
                  }}
                >
                  <h3>Variant {variant.variant_id}</h3>
                  <p>
                    <strong>Name:</strong> {variant.name}
                  </p>
                  <div
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '1fr 1fr',
                      gap: '10px',
                      marginTop: '15px',
                    }}
                  >
                    <div
                      style={{
                        textAlign: 'center',
                        padding: '10px',
                        backgroundColor: 'white',
                        borderRadius: '4px',
                      }}
                    >
                      <div
                        style={{
                          fontSize: '24px',
                          fontWeight: 'bold',
                          color: '#007bff',
                        }}
                      >
                        {variant.impressions}
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>
                        Impressions
                      </div>
                    </div>
                    <div
                      style={{
                        textAlign: 'center',
                        padding: '10px',
                        backgroundColor: 'white',
                        borderRadius: '4px',
                      }}
                    >
                      <div
                        style={{
                          fontSize: '24px',
                          fontWeight: 'bold',
                          color: '#28a745',
                        }}
                      >
                        {variant.clicks}
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>
                        Clicks
                      </div>
                    </div>
                    <div
                      style={{
                        textAlign: 'center',
                        padding: '10px',
                        backgroundColor: 'white',
                        borderRadius: '4px',
                      }}
                    >
                      <div
                        style={{
                          fontSize: '24px',
                          fontWeight: 'bold',
                          color: '#dc3545',
                        }}
                      >
                        {variant.conversions}
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>
                        Conversions
                      </div>
                    </div>
                    <div
                      style={{
                        textAlign: 'center',
                        padding: '10px',
                        backgroundColor: 'white',
                        borderRadius: '4px',
                      }}
                    >
                      <div
                        style={{
                          fontSize: '24px',
                          fontWeight: 'bold',
                          color: '#ffc107',
                        }}
                      >
                        {(variant.conversion_rate * 100).toFixed(2)}%
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>
                        Conv. Rate
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div
            style={{
              marginTop: '30px',
              padding: '20px',
              backgroundColor: '#e9ecef',
              borderRadius: '8px',
            }}
          >
            <h3>Quick Actions</h3>
            <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
              <button
                onClick={() => (window.location.href = '/')}
                style={{
                  padding: '10px 20px',
                  backgroundColor: '#28a745',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer',
                }}
              >
                View Live Experiment
              </button>
              <button
                onClick={() => (window.location.href = '/analytics')}
                style={{
                  padding: '10px 20px',
                  backgroundColor: '#17a2b8',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer',
                }}
              >
                Detailed Analytics
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default Dashboard;
