import { useCallback, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { getErrorMessage } from '../utils/errorHelper';

export default function ProductsPage() {
  const [products, setProducts] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', sku: '', description: '', price: '', stock: 0, is_active: true });

  const fetchProducts = useCallback(async () => {
    setError('');
    try {
      const params = { page };
      if (search) params.search = search;
      const { data } = await axiosClient.get('/operations/products/', { params });
      setProducts(data.results || []);
      setCount(data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [page, search]);

  useEffect(() => {
    fetchProducts();
  }, [fetchProducts]);

  const openCreate = () => {
    setEditing(null);
    setForm({ name: '', sku: '', description: '', price: '', stock: 0, is_active: true });
    setModalOpen(true);
  };

  const openEdit = (p) => {
    setEditing(p);
    setForm({ name: p.name, sku: p.sku, description: p.description || '', price: p.price, stock: p.stock, is_active: p.is_active });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editing) {
        await axiosClient.patch(`/operations/products/${editing.id}/`, form);
      } else {
        await axiosClient.post('/operations/products/', form);
      }
      setModalOpen(false);
      fetchProducts();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (p) => {
    if (!window.confirm(`Delete product "${p.name}"?`)) return;
    try {
      await axiosClient.delete(`/operations/products/${p.id}/`);
      fetchProducts();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const totalPages = Math.max(1, Math.ceil(count / 10));

  return (
    <div className="card">
      <div className="row-between">
        <h2>Products</h2>
        <Can module="products" action="create">
          <button className="btn btn-primary" onClick={openCreate}>+ Add Product</button>
        </Can>
      </div>

      <div className="row-gap" style={{ marginBottom: '1rem' }}>
        <input
          className="input"
          style={{ maxWidth: 260 }}
          placeholder="Search name or SKU..."
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1); }}
        />
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Name</th>
              <th>Price</th>
              <th>Stock</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {products.length === 0 ? (
              <tr><td colSpan="6">No products found.</td></tr>
            ) : products.map((p) => (
              <tr key={p.id}>
                <td><code>{p.sku}</code></td>
                <td>{p.name}</td>
                <td>${p.price}</td>
                <td>{p.stock}</td>
                <td>
                  <span className={`badge ${p.is_active ? 'badge-green' : 'badge-red'}`}>
                    {p.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td className="row-gap">
                  <Can module="products" action="edit">
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(p)}>Edit</button>
                  </Can>
                  <Can module="products" action="delete">
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(p)}>Delete</button>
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
            <h3 style={{ marginBottom: '1rem' }}>{editing ? 'Edit Product' : 'Add Product'}</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Name</label>
                <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>SKU</label>
                <input className="input" value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Price</label>
                <input className="input" type="number" step="0.01" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Stock</label>
                <input className="input" type="number" value={form.stock} onChange={(e) => setForm({ ...form, stock: Number(e.target.value) })} required />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea className="input" rows="2" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <div className="row-gap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}