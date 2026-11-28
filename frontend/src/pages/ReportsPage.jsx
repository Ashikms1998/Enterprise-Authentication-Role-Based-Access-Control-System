import { useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { getErrorMessage } from '../utils/errorHelper';

export default function ReportsPage() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    axiosClient.get('/operations/reports/')
      .then(({ data }) => setSummary(data))
      .catch((err) => setError(getErrorMessage(err)));
  }, []);

  const handleExportCsv = async () => {
    setError('');
    try {
      const response = await axiosClient.get('/operations/reports/export/', {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'orders_report.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err, 'Export failed.'));
    }
  };

  return (
    <div>
      <div className="card row-between">
        <h2>System Reports</h2>
        <Can module="reports" action="export">
          <button className="btn btn-success" onClick={handleExportCsv}>Export Orders CSV</button>
        </Can>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {summary && (
        <>
          <div className="grid-cards" style={{ marginBottom: '1.25rem' }}>
            <div className="card"><h4>Total Users</h4><h2>{summary.total_users}</h2></div>
            <div className="card"><h4>Active Users</h4><h2>{summary.active_users}</h2></div>
            <div className="card"><h4>Active Roles</h4><h2>{summary.total_roles}</h2></div>
            <div className="card"><h4>Products</h4><h2>{summary.total_products}</h2></div>
            <div className="card"><h4>Total Orders</h4><h2>{summary.total_orders}</h2></div>
            <div className="card"><h4>Total Revenue</h4><h2>${summary.total_revenue.toFixed(2)}</h2></div>
          </div>

          <div className="card">
            <h3 style={{ marginBottom: '0.75rem' }}>Orders by Status</h3>
            <table>
              <thead>
                <tr><th>Status</th><th>Count</th></tr>
              </thead>
              <tbody>
                {summary.orders_by_status.map((row) => (
                  <tr key={row.status}>
                    <td><span className="badge badge-blue">{row.status}</span></td>
                    <td>{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}