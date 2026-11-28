import { useCallback, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../utils/errorHelper';

export default function OrdersPage() {
  const { hasPermission } = useAuth();
  const [orders, setOrders] = useState([]);
  const [products, setProducts] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ product: '', quantity: 1, notes: '' });

  const fetchOrders = useCallback(async () => {
    setError('');
    try {
      const { data } = await axiosClient.get('/operations/orders/', { params: { page } });
      setOrders(data.results || []);
      setCount(data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [page]);

  useEffect(() => {
    fetchOrders();
  }, [fetchOrders]);

  useEffect(() => {
    if (hasPermission('products', 'view')) {
      axiosClient.get('/operations/products/', { params: { page_size: 100 } })
        .then(({ data }) => setProducts(data.results || []))
        .catch(() => {});
    }
  }, [hasPermission]);

  const handleCreateOrder = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await axiosClient.post('/operations/orders/', {
        product: Number(form.product),
        quantity: Number(form.quantity),
        notes: form.notes,
      });
      setModalOpen(false);
      setForm({ product: '', quantity: 1, notes: '' });
      fetchOrders();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleStatusUpdate = async (orderId, newStatus) => {
    setError('');
    try {
      await axiosClient.patch(`/operations/orders/${orderId}/`, { status: newStatus });
      fetchOrders();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleCancelOrder = async (orderId) => {
    if (!window.confirm(`Cancel Order #${orderId}?`)) return;
    setError('');
    try {
      await axiosClient.post(`/operations/orders/${orderId}/cancel/`);
      fetchOrders();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const totalPages = Math.max(1, Math.ceil(count / 10));

  return (
    <div className="card">
      <div className="row-between">
        <h2>Orders</h2>
        <Can module="orders" action="create">
          <button className="btn btn-primary" onClick={() => setModalOpen(true)}>+ Place Order</button>
        </Can>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Customer</th>
              <th>Product</th>
              <th>Qty</th>
              <th>Total</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {orders.length === 0 ? (
              <tr><td colSpan="7">No orders found.</td></tr>
            ) : orders.map((o) => (
              <tr key={o.id}>
                <td>#{o.id}</td>
                <td>{o.customer_email}</td>
                <td>{o.product_name}</td>
                <td>{o.quantity}</td>
                <td>${o.total_price}</td>
                <td>
                  <span className={`badge ${o.status === 'cancelled' ? 'badge-red' : o.status === 'completed' ? 'badge-green' : 'badge-blue'}`}>
                    {o.status}
                  </span>
                </td>
                <td className="row-gap">
                  <Can module="orders" action="edit">
                    <select
                      style={{ width: 'auto', padding: '0.25rem 0.45rem' }}
                      value={o.status}
                      onChange={(e) => handleStatusUpdate(o.id, e.target.value)}
                    >
                      <option value="pending">pending</option>
                      <option value="processing">processing</option>
                      <option value="completed">completed</option>
                      <option value="cancelled">cancelled</option>
                    </select>
                  </Can>
                  <Can module="orders" action="cancel">
                    {o.status !== 'cancelled' && o.status !== 'completed' && (
                      <button className="btn btn-danger btn-sm" onClick={() => handleCancelOrder(o.id)}>
                        Cancel
                      </button>
                    )}
                  </Can>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="row-between" style={{ marginTop: '1rem' }}>
        <span style={{ fontSize: '0.85rem', color: '#6b7280' }}>Page {page} of {totalPages}</span>
        <div className="row-gap">
          <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</button>
          <button className="btn btn-secondary btn-sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      </div>

      {modalOpen && (
        <div className="modal-backdrop">
          <div className="modal-box">
            <h3 style={{ marginBottom: '1rem' }}>Place Order</h3>
            <form onSubmit={handleCreateOrder}>
              <div className="form-group">
                <label>Product</label>
                <select value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value })} required>
                  <option value="">Select a product...</option>
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} (${p.price})</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>Quantity</label>
                <input className="input" type="number" min="1" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Notes</label>
                <textarea className="input" rows="2" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
              </div>
              <div className="row-gap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Place Order</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}