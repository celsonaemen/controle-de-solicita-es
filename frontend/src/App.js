import React, { useEffect, useMemo, useState } from 'react';

const API_BASE = process.env.REACT_APP_API_BASE_URL || 'http://127.0.0.1:5001';

const statusOptions = [
  { value: '', label: 'Todos' },
  { value: 'novo', label: 'Novo' },
  { value: 'visto', label: 'Visto' },
  { value: 'em_andamento', label: 'Em andamento' },
  { value: 'concluido', label: 'Concluido' },
];

const pageSizeOptions = [10, 20, 50];

export default function App() {
  const [pedidos, setPedidos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');
  const [remetenteFilter, setRemetenteFilter] = useState('');
  const [empresaFilter, setEmpresaFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [debouncedRemetente, setDebouncedRemetente] = useState('');
  const [debouncedEmpresa, setDebouncedEmpresa] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [sortBy, setSortBy] = useState('data');
  const [sortDir, setSortDir] = useState('desc');
  const [pageSize, setPageSize] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedRemetente(remetenteFilter), 300);
    return () => clearTimeout(t);
  }, [remetenteFilter]);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedEmpresa(empresaFilter), 300);
    return () => clearTimeout(t);
  }, [empresaFilter]);

  const query = useMemo(() => {
    const p = new URLSearchParams();
    if (statusFilter) p.set('status', statusFilter);
    if (debouncedRemetente) p.set('remetente', debouncedRemetente);
    if (debouncedEmpresa) p.set('empresa', debouncedEmpresa);
    return p.toString();
  }, [statusFilter, debouncedRemetente, debouncedEmpresa]);

  const fmtDate = (value) => {
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return '-';
    return d.toLocaleString('pt-BR');
  };

  const statusLabel = (value) => {
    const found = statusOptions.find((s) => s.value === value);
    return found ? found.label : value;
  };

  const loadPedidos = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${API_BASE}/pedidos${query ? `?${query}` : ''}`);
      if (!res.ok) throw new Error(`Falha ao carregar pedidos (${res.status})`);
      const data = await res.json();
      setPedidos(Array.isArray(data) ? data : []);
    } catch (e) {
      console.error(e);
      setPedidos([]);
      setError('Nao foi possivel carregar os pedidos.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPedidos();
  }, [query]);

  useEffect(() => {
    setCurrentPage(1);
  }, [statusFilter, debouncedRemetente, debouncedEmpresa, dateFrom, dateTo, sortBy, sortDir, pageSize]);

  useEffect(() => {
    if (!success) return undefined;
    const t = setTimeout(() => setSuccess(''), 2200);
    return () => clearTimeout(t);
  }, [success]);

  const updateStatus = async (id, status) => {
    setError('');
    setSuccess('');
    try {
      const res = await fetch(`${API_BASE}/pedidos/${id}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      });
      if (!res.ok) {
        setError('Falha ao atualizar status.');
        return;
      }
      setSuccess('Status atualizado com sucesso.');
      loadPedidos();
    } catch (e) {
      console.error(e);
      setError('Falha de rede ao atualizar status.');
    }
  };

  const openAttachment = async (id) => {
    setError('');
    setSuccess('');
    try {
      const res = await fetch(`${API_BASE}/anexo/${id}`);
      if (!res.ok) {
        setError('Nao foi possivel abrir o anexo.');
        return;
      }
      setSuccess('Anexo aberto no aplicativo padrao.');
    } catch (e) {
      console.error(e);
      setError('Falha de rede ao abrir o anexo.');
    }
  };

  const filteredAndSorted = useMemo(() => {
    let list = [...pedidos];

    if (dateFrom) {
      const from = new Date(`${dateFrom}T00:00:00`);
      list = list.filter((p) => new Date(p.data) >= from);
    }

    if (dateTo) {
      const to = new Date(`${dateTo}T23:59:59`);
      list = list.filter((p) => new Date(p.data) <= to);
    }

    list.sort((a, b) => {
      const dir = sortDir === 'asc' ? 1 : -1;
      if (sortBy === 'data') {
        return (new Date(a.data).getTime() - new Date(b.data).getTime()) * dir;
      }
      const av = String(a[sortBy] || '').toLowerCase();
      const bv = String(b[sortBy] || '').toLowerCase();
      if (av < bv) return -1 * dir;
      if (av > bv) return 1 * dir;
      return 0;
    });

    return list;
  }, [pedidos, dateFrom, dateTo, sortBy, sortDir]);

  const metrics = useMemo(() => {
    const total = filteredAndSorted.length;
    const novos = filteredAndSorted.filter((p) => p.status === 'novo').length;
    const andamento = filteredAndSorted.filter((p) => p.status === 'em_andamento').length;
    const concluidos = filteredAndSorted.filter((p) => p.status === 'concluido').length;
    const sla = total ? Math.round((concluidos / total) * 100) : 0;
    return { total, novos, andamento, concluidos, sla };
  }, [filteredAndSorted]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSorted.length / pageSize));
  const safeCurrentPage = Math.min(currentPage, totalPages);
  const start = (safeCurrentPage - 1) * pageSize;
  const end = start + pageSize;
  const paginated = filteredAndSorted.slice(start, end);

  const requestSort = (key) => {
    if (sortBy === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
      return;
    }
    setSortBy(key);
    setSortDir('asc');
  };

  const sortIndicator = (key) => {
    if (sortBy !== key) return '↕';
    return sortDir === 'asc' ? '↑' : '↓';
  };

  const clearFilters = () => {
    setStatusFilter('');
    setRemetenteFilter('');
    setEmpresaFilter('');
    setDateFrom('');
    setDateTo('');
  };

  return (
    <div className="shell">
      <div className="bg-orb bg-orb-a" />
      <div className="bg-orb bg-orb-b" />

      <div className="layout">
        <aside className="sidebar">
          <div className="brand">
            <div className="brand-mark">PX</div>
            <div>
              <strong>Passagex Console</strong>
              <span>Enterprise Suite</span>
            </div>
          </div>
          <nav className="menu">
            <button className="menu-item active">Pedidos</button>
            <button className="menu-item">Analitico</button>
            <button className="menu-item">Clientes</button>
            <button className="menu-item">Configuracoes</button>
          </nav>
          <div className="side-foot">
            <span>Modo Operacional</span>
            <strong>Online</strong>
          </div>
        </aside>

        <main className="page">
          <header className="hero">
            <div>
              <p className="kicker">OPERATIONS CONTROL</p>
              <h1>Gestao de Pedidos de Passagens</h1>
              <p className="subtitle">Visao consolidada com priorizacao operacional, rastreio de status e produtividade da equipe.</p>
            </div>
            <div className="hero-actions">
              <button className="btn" onClick={clearFilters}>Limpar filtros</button>
              <button className="btn btn-primary" onClick={loadPedidos} disabled={loading}>
                {loading ? 'Atualizando...' : 'Atualizar painel'}
              </button>
            </div>
          </header>

          <section className="stats-grid">
            <article className="stat-card"><span>Total</span><strong>{metrics.total}</strong></article>
            <article className="stat-card"><span>Novos</span><strong>{metrics.novos}</strong></article>
            <article className="stat-card"><span>Em andamento</span><strong>{metrics.andamento}</strong></article>
            <article className="stat-card"><span>Concluidos</span><strong>{metrics.concluidos}</strong></article>
            <article className="stat-card highlight"><span>Taxa de conclusao</span><strong>{metrics.sla}%</strong></article>
          </section>

          <section className="filters filters-advanced">
            <input
              placeholder="Buscar remetente/e-mail"
              value={remetenteFilter}
              onChange={(e) => setRemetenteFilter(e.target.value)}
            />
            <input
              placeholder="Filtrar por empresa"
              value={empresaFilter}
              onChange={(e) => setEmpresaFilter(e.target.value)}
            />
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              {statusOptions.map((s) => (
                <option key={s.value} value={s.value}>{s.label}</option>
              ))}
            </select>
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
            <select value={pageSize} onChange={(e) => setPageSize(Number(e.target.value))}>
              {pageSizeOptions.map((size) => (
                <option key={size} value={size}>{size} por pagina</option>
              ))}
            </select>
          </section>

          {error && <div className="notice notice-error">{error}</div>}
          {success && <div className="notice notice-success">{success}</div>}

          <section className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th><button className="sort-btn" onClick={() => requestSort('remetente')}>Remetente {sortIndicator('remetente')}</button></th>
                  <th><button className="sort-btn" onClick={() => requestSort('assunto')}>Assunto/Mensagem {sortIndicator('assunto')}</button></th>
                  <th><button className="sort-btn" onClick={() => requestSort('data')}>Data {sortIndicator('data')}</button></th>
                  <th><button className="sort-btn" onClick={() => requestSort('status')}>Status {sortIndicator('status')}</button></th>
                  <th>Anexo</th>
                </tr>
              </thead>
              <tbody>
                {paginated.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div className="sender">{p.remetente}</div>
                      <div className="company">{p.empresa}</div>
                    </td>
                    <td>
                      <strong>{p.assunto || '(Sem assunto)'}</strong>
                      <div className="message-preview">{p.mensagem || '(Sem previa)'}</div>
                    </td>
                    <td>{fmtDate(p.data)}</td>
                    <td>
                      <div className={`status-pill status-${p.status}`}>{statusLabel(p.status)}</div>
                      <select value={p.status} onChange={(e) => updateStatus(p.id, e.target.value)}>
                        {statusOptions.filter((s) => s.value).map((s) => (
                          <option key={s.value} value={s.value}>{s.label}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <button className="btn btn-secondary" onClick={() => openAttachment(p.id)}>
                        Abrir {p.arquivo_nome}
                      </button>
                    </td>
                  </tr>
                ))}
                {!paginated.length && !loading && (
                  <tr>
                    <td colSpan="5">
                      <div className="empty-state">
                        <strong>Nenhum pedido encontrado</strong>
                        <span>Ajuste os filtros para visualizar resultados.</span>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>

          <footer className="pagination">
            <span>Mostrando {filteredAndSorted.length ? start + 1 : 0}-{Math.min(end, filteredAndSorted.length)} de {filteredAndSorted.length}</span>
            <div className="pagination-actions">
              <button className="btn" onClick={() => setCurrentPage((p) => Math.max(1, p - 1))} disabled={safeCurrentPage <= 1}>Anterior</button>
              <span>Pagina {safeCurrentPage} de {totalPages}</span>
              <button className="btn" onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))} disabled={safeCurrentPage >= totalPages}>Proxima</button>
            </div>
          </footer>
        </main>
      </div>
    </div>
  );
}
