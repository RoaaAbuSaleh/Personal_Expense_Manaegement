// MoneyWise frontend - every action goes through the Flask API (Tier 2) to the SQLite database (Tier 3).
const $ = id => document.getElementById(id);
const money = n => '$' + Number(n || 0).toFixed(2);
const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const monthLabel = m => MONTHS[+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4);
const thisMonth = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0'); };
const escapeHtml = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let currentUser = null, categories = [];

async function api(method, url, data) {
  try {
    const res = await fetch(url, {method, headers: {'Content-Type': 'application/json'}, body: data ? JSON.stringify(data) : undefined});
    const json = await res.json().catch(() => ({success: false, message: 'Unexpected server response.'}));
    if (res.status === 401 && currentUser) { currentUser = null; showPage('login'); }
    return json;
  } catch { return {success: false, message: 'Cannot reach the server. Is the backend running?'}; }
}
const setMsg = (id, text, ok) => { const el = $(id); el.textContent = text || ''; el.className = ok ? 'success' : 'error'; };

async function showPage(id) {
  if (!currentUser && id !== 'login') id = 'login';
  if (id === 'admin' && currentUser?.role !== 'Admin') { alert('Access denied: Admin only.'); id = 'transactions'; }
  document.querySelectorAll('.page').forEach(p => p.classList.add('hidden'));
  $(id).classList.remove('hidden');
  $('mainNav').classList.toggle('hidden', id === 'login');
  $('adminNav').classList.toggle('hidden', currentUser?.role !== 'Admin');
  $('whoami').textContent = currentUser ? currentUser.full_name + ' (' + currentUser.role + ')' : '';
  if (id === 'login') return;
  await loadCategories();
  if (id === 'transactions') renderTransactions();
  if (id === 'add') setupAdd();
  if (id === 'edit') renderEditRows();
  if (id === 'budget') renderBudget();
  if (id === 'admin') renderAdmin();
}
async function loadCategories() { const r = await api('GET', '/api/categories'); if (r.success) categories = r.categories; }

// ---------- FR-1 login / logout ----------
$('loginForm').addEventListener('submit', async e => {
  e.preventDefault();
  const r = await api('POST', '/api/login', {username: $('username').value.trim(), password: $('password').value});
  if (!r.success) { setMsg('loginError', r.message); return; }
  currentUser = r.user; setMsg('loginError', ''); $('password').value = '';
  showPage(r.page);
});
async function logout() { await api('POST', '/api/logout'); currentUser = null; $('username').value = ''; $('password').value = ''; showPage('login'); }

// ---------- FR-2 browse and filter ----------
function fillSelect(id, options, first) {
  const el = $(id), old = el.value;
  el.innerHTML = `<option value="">${first}</option>` + options.map(o => `<option value="${escapeHtml(o[0])}">${escapeHtml(o[1])}</option>`).join('');
  if ([...el.options].some(o => o.value === old)) el.value = old;
}
async function fillFilters() {
  const r = await api('GET', '/api/transactions');
  const months = r.success ? [...new Set(r.transactions.map(t => t.date.slice(0, 7)))].sort().reverse() : [];
  const monthOpts = months.map(m => [m, monthLabel(m)]), catOpts = categories.map(c => [c.id_category, c.name_category]);
  fillSelect('filterMonth', monthOpts, 'All months'); fillSelect('editMonth', monthOpts, 'All months');
  fillSelect('filterCategory', catOpts, 'All categories'); fillSelect('editCategory', catOpts, 'All categories');
}
function query(month, category, type) {
  const p = new URLSearchParams(); if (month) p.set('month', month); if (category) p.set('category', category); if (type) p.set('type', type);
  return '/api/transactions?' + p;
}
async function renderTransactions() {
  await fillFilters(); setMsg('txError', '');
  const r = await api('GET', query($('filterMonth').value, $('filterCategory').value, $('filterType').value));
  if (!r.success) { setMsg('txError', r.message); return; }
  $('transactionRows').innerHTML = r.transactions.length ? r.transactions.map(t => {
    const cls = t.type === 'Income' ? 'income-text' : 'expense-text';
    return `<tr><td>${t.date}</td><td class="${cls}">${t.type}</td><td>${escapeHtml(t.category)}</td><td class="${cls}">${t.type === 'Income' ? '+' : '-'}${money(t.amount)}</td><td>${escapeHtml(t.note || '—')}</td></tr>`;
  }).join('') : '<tr><td colspan="5">No transactions found.</td></tr>';
  $('totalIncome').textContent = money(r.total_income); $('totalExpenses').textContent = money(r.total_expense);
}
function clearFilters() { $('filterMonth').value = ''; $('filterCategory').value = ''; $('filterType').value = ''; renderTransactions(); }

// ---------- FR-3 add ----------
function setupAdd() {
  const type = document.querySelector('input[name="type"]:checked').value;
  $('category').innerHTML = '<option value="">Select category</option>' +
    categories.filter(c => c.type === type).map(c => `<option value="${c.id_category}">${escapeHtml(c.name_category)}</option>`).join('');
  if (!$('date').value) $('date').value = new Date().toISOString().slice(0, 10);
}
document.querySelectorAll('input[name="type"]').forEach(r => r.addEventListener('change', setupAdd));
$('addForm').addEventListener('submit', async e => {
  e.preventDefault();
  const r = await api('POST', '/api/transactions', {id_category: $('category').value ? Number($('category').value) : null,
    amount: $('amount').value, date: $('date').value, note: $('note').value.trim()});
  if (!r.success) { setMsg('addMessage', r.message); return; }
  setMsg('addMessage', r.message + (r.warning ? ' ' + r.warning : ''), !r.warning);
  if (r.warning) $('addMessage').style.color = '#bd3945'; else $('addMessage').style.color = '';
  const keep = document.querySelector('input[name="type"]:checked').value;
  $('addForm').reset(); document.querySelector(`input[name="type"][value="${keep}"]`).checked = true; $('date').value = ''; setupAdd();
});

// ---------- FR-4 edit / delete ----------
async function renderEditRows() {
  await fillFilters();
  const r = await api('GET', query($('editMonth').value, $('editCategory').value, ''));
  $('editRows').innerHTML = r.success && r.transactions.length ? r.transactions.map(t =>
    `<div class="edit-item"><div><b>${escapeHtml(t.category)} · ${money(t.amount)}</b><small>${t.date} · ${t.type} · ${escapeHtml(t.note || 'No note')}</small></div>
     <button class="small-btn" onclick="editTransaction(${t.id_transaction})">Edit</button>
     <button class="small-btn delete-btn" onclick="deleteTransaction(${t.id_transaction})">Delete</button></div>`).join('')
    : '<p class="muted">No transactions found.</p>';
}
async function editTransaction(id) {
  const amount = prompt('Enter new amount:'); if (amount === null) return;
  const note = prompt('Enter new note (leave empty to keep it):'); if (note === null) return;
  const data = {amount}; if (note.trim()) data.note = note.trim();
  const r = await api('PUT', '/api/transactions/' + id, data);
  setMsg('editMessage', r.message + (r.budget_exceeded ? ' Monthly budget exceeded!' : ''), r.success && !r.budget_exceeded);
  renderEditRows();
}
async function deleteTransaction(id) {
  if (!confirm('Delete this transaction?')) return;
  const r = await api('DELETE', '/api/transactions/' + id);
  setMsg('editMessage', r.message, r.success); renderEditRows();
}

// ---------- FR-5 budget and report ----------
async function saveCap() {
  const month = $('budgetMonth').value || thisMonth();
  const r = await api('PUT', '/api/budget/' + month, {budget_cap: $('budgetCap').value});
  if (!r.success) { setMsg('budgetMessage', r.message); return; }
  setMsg('budgetMessage', ''); renderBudget();
}
async function renderBudget() {
  if (!$('budgetMonth').value) $('budgetMonth').value = thisMonth();
  const month = $('budgetMonth').value, r = await api('GET', '/api/report/' + month);
  if (!r.success) { setMsg('budgetMessage', r.message); return; }
  setMsg('budgetMessage', '');
  const hasCap = r.budget_cap !== null, over = r.over_budget;
  $('budgetCapLabel').textContent = hasCap ? money(r.budget_cap) : 'No cap set';
  $('budgetCap').value = hasCap ? r.budget_cap : '';
  $('budgetIncome').textContent = money(r.income); $('budgetExpenses').textContent = money(r.expense); $('budgetSaving').textContent = money(r.saving);
  $('usedLabel').textContent = 'Used ' + Math.round(r.percent_used) + '%';
  $('remainingLabel').textContent = hasCap ? 'Remaining ' + money(Math.max(0, r.budget_cap - r.expense)) : 'Set a cap to track usage';
  $('progressBar').style.width = Math.min(100, r.percent_used) + '%'; $('progressBar').classList.toggle('over', over);
  $('budgetStatus').textContent = over ? 'Monthly budget exceeded! You are over your cap.' : hasCap ? 'You are within your monthly budget!' : 'No monthly cap set for this month.';
  $('budgetStatus').classList.toggle('over', over);
  // chart: last 5 months that have transactions
  const all = await api('GET', '/api/transactions');
  const months = all.success ? [...new Set(all.transactions.map(t => t.date.slice(0, 7)))].sort().slice(-5) : [];
  const reps = await Promise.all(months.map(m => api('GET', '/api/report/' + m)));
  $('monthlyChart').innerHTML = reps.map((z, i) => {
    const max = Math.max(z.income, z.expense, 1);
    return `<div class="month-bars"><div class="bar income" title="Income ${money(z.income)}" style="height:${z.income / max * 100}%"></div><div class="bar expense" title="Expenses ${money(z.expense)}" style="height:${z.expense / max * 100}%"></div><span class="month-label">${MONTHS[+months[i].slice(5, 7) - 1].slice(0, 3)}</span></div>`;
  }).join('') || '<p class="muted">Add transactions to see your report.</p>';
}

// ---------- Admin ----------
async function renderAdmin() {
  const u = await api('GET', '/api/admin/users');
  if (!u.success) { setMsg('adminMessage', u.message); return; }
  $('userRows').innerHTML = u.users.map(x => `<tr><td>${escapeHtml(x.full_name)}</td><td>${escapeHtml(x.username)}</td><td>${x.role}</td>
    <td><button class="small-btn" onclick="changeUser(${x.id_user})">Edit</button> <button class="small-btn delete-btn" onclick="removeUser(${x.id_user})">Delete</button></td></tr>`).join('');
  window._users = u.users;
  $('categoryRows').innerHTML = categories.map(c => `<div class="category-row"><span><b>${escapeHtml(c.name_category)}</b> · ${c.type}</span>
    <span><button onclick="editCategory(${c.id_category})">Edit</button> <button onclick="removeCategory(${c.id_category})">Delete</button></span></div>`).join('');
}
const adminDone = async r => { setMsg('adminMessage', r.message, r.success); await loadCategories(); renderAdmin(); };
async function addUser() {
  const full_name = prompt('Full name:'); if (!full_name) return;
  const username = prompt('Username:'); if (!username) return;
  const password = prompt('Temporary password (4+ characters):'); if (!password) return;
  const role = prompt('Role: User or Admin', 'User'); if (!role) return;
  adminDone(await api('POST', '/api/admin/users', {full_name, username, password, role}));
}
async function changeUser(id) {
  const u = window._users.find(x => x.id_user === id);
  const full_name = prompt('Full name:', u.full_name); if (!full_name) return;
  const role = prompt('Role: User or Admin', u.role); if (!role) return;
  adminDone(await api('PUT', '/api/admin/users/' + id, {full_name, role}));
}
async function removeUser(id) { if (confirm('Delete this user and all of their transactions and budgets?')) adminDone(await api('DELETE', '/api/admin/users/' + id)); }
async function addCategory() {
  const name = prompt('Category name:'); if (!name) return;
  const type = prompt('Type: Income or Expense', 'Expense'); if (!type) return;
  adminDone(await api('POST', '/api/admin/categories', {name, type}));
}
async function editCategory(id) {
  const c = categories.find(x => x.id_category === id);
  const name = prompt('Category name:', c.name_category); if (!name) return;
  const type = prompt('Type: Income or Expense', c.type); if (!type) return;
  adminDone(await api('PUT', '/api/admin/categories/' + id, {name, type}));
}
async function removeCategory(id) { if (confirm('Delete this category?')) adminDone(await api('DELETE', '/api/admin/categories/' + id)); }

// Restore the session after a page refresh (data itself always comes from the database)
(async () => { const r = await api('GET', '/api/me'); if (r.success) { currentUser = r.user; showPage(r.page); } else showPage('login'); })();
