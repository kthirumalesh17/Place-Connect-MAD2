/* =============================================================
   PlaceConnect – Vue 3 + Vue Router SPA (CDN build)
   All components defined as plain objects, no build step needed.
   ============================================================= */

// ── Global API helper ──────────────────────────────────────────
const api = {
  async request(method, url, body = null, isForm = false) {
    const opts = {
      method,
      credentials: "same-origin",
      headers: {},
    };
    if (body) {
      if (isForm) {
        opts.body = body; // FormData – let browser set Content-Type
      } else {
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
      }
    }
    const res = await fetch(url, opts);
    const ct = res.headers.get("Content-Type") || "";
    if (ct.includes("application/json")) {
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Request failed");
      return data;
    }
    // binary / csv
    if (!res.ok) throw new Error("Request failed");
    return res;
  },
  get:    (url)        => api.request("GET",  url),
  post:   (url, body)  => api.request("POST", url, body),
  put:    (url, body)  => api.request("PUT",  url, body),
  delete: (url)        => api.request("DELETE", url),
  upload: (url, form)  => api.request("PUT",  url, form, true),
};

// ── Shared state ───────────────────────────────────────────────
const store = Vue.reactive({
  user: null,        // { id, email, role }
  ready: false,      // true once /api/auth/me resolved
  toast: null,       // { msg, type } transient alert
});

function showToast(msg, type = "success") {
  store.toast = { msg, type };
  setTimeout(() => { store.toast = null; }, 3500);
}

// ── Navbar component ──────────────────────────────────────────
const AppNavbar = {
  template: `
  <nav class="navbar navbar-expand-lg sticky-top">
    <div class="container">
      <router-link class="navbar-brand d-flex align-items-center gap-2" to="/">
        <div class="brand-icon"><i class="bi bi-mortarboard-fill"></i></div>
        <span class="fw-bold">PlaceConnect</span>
      </router-link>
      <button class="navbar-toggler border-0" type="button" data-bs-toggle="collapse" data-bs-target="#mainNav">
        <span class="navbar-toggler-icon"></span>
      </button>
      <div class="collapse navbar-collapse" id="mainNav">
        <ul class="navbar-nav ms-auto align-items-center gap-1">
          <template v-if="user">
            <!-- Admin links -->
            <template v-if="user.role==='admin'">
              <li class="nav-item"><router-link class="nav-link" to="/admin/dashboard"><i class="bi bi-speedometer2 me-1"></i>Dashboard</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/admin/companies"><i class="bi bi-building me-1"></i>Companies</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/admin/students"><i class="bi bi-people me-1"></i>Students</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/admin/drives"><i class="bi bi-briefcase me-1"></i>Drives</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/admin/applications"><i class="bi bi-file-earmark-text me-1"></i>Applications</router-link></li>
            </template>
            <!-- Company links -->
            <template v-else-if="user.role==='company'">
              <li class="nav-item"><router-link class="nav-link" to="/company/dashboard"><i class="bi bi-speedometer2 me-1"></i>Dashboard</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/company/drives"><i class="bi bi-briefcase me-1"></i>My Drives</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/company/profile"><i class="bi bi-building me-1"></i>Profile</router-link></li>
            </template>
            <!-- Student links -->
            <template v-else-if="user.role==='student'">
              <li class="nav-item"><router-link class="nav-link" to="/student/dashboard"><i class="bi bi-speedometer2 me-1"></i>Dashboard</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/student/drives"><i class="bi bi-briefcase me-1"></i>Browse Drives</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/student/profile"><i class="bi bi-person me-1"></i>Profile</router-link></li>
              <li class="nav-item"><router-link class="nav-link" to="/student/history"><i class="bi bi-clock-history me-1"></i>History</router-link></li>
            </template>
            <!-- User dropdown -->
            <li class="nav-item dropdown ms-2">
              <a class="nav-link dropdown-toggle d-flex align-items-center gap-2" href="#" role="button" data-bs-toggle="dropdown">
                <div class="user-avatar"><i class="bi bi-person-fill"></i></div>
                <span class="d-none d-lg-inline">{{ user.email }}</span>
              </a>
              <ul class="dropdown-menu dropdown-menu-end shadow-sm border-0">
                <li><span class="dropdown-item-text text-muted small"><i class="bi bi-shield-check me-1"></i>{{ capitalize(user.role) }}</span></li>
                <li><hr class="dropdown-divider"></li>
                <li><a class="dropdown-item text-danger" href="#" @click.prevent="logout"><i class="bi bi-box-arrow-right me-1"></i>Sign Out</a></li>
              </ul>
            </li>
          </template>
          <template v-else>
            <li class="nav-item"><router-link class="nav-link" to="/login">Sign In</router-link></li>
            <li class="nav-item"><router-link class="btn btn-primary btn-sm px-3" to="/register">Register</router-link></li>
          </template>
        </ul>
      </div>
    </div>
  </nav>`,
  computed: { user() { return store.user; } },
  methods: {
    capitalize(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : ""; },
    async logout() {
      try { await api.post("/api/auth/logout"); } catch (_) {}
      store.user = null;
      this.$router.push("/login");
    },
  },
};

// ── Toast component ────────────────────────────────────────────
const AppToast = {
  template: `
  <div v-if="toast" class="position-fixed bottom-0 end-0 p-3" style="z-index:9999">
    <div class="toast show align-items-center border-0"
         :class="'text-bg-' + (toast.type==='error'?'danger':toast.type)">
      <div class="d-flex">
        <div class="toast-body fw-medium">{{ toast.msg }}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" @click="store.toast=null"></button>
      </div>
    </div>
  </div>`,
  computed: { toast() { return store.toast; } },
  data() { return { store }; },
};

// ── Login page ─────────────────────────────────────────────────
const LoginPage = {
  template: `
  <div class="row justify-content-center mt-5">
    <div class="col-md-5 col-lg-4">
      <div class="card auth-card shadow-sm border-0 p-4">
        <div class="text-center mb-4">
          <div class="auth-icon mx-auto mb-3"><i class="bi bi-mortarboard-fill"></i></div>
          <h4 class="fw-bold">Welcome back</h4>
          <p class="text-muted small">Sign in to PlaceConnect</p>
        </div>
        <form @submit.prevent="submit">
          <div class="mb-3">
            <label class="form-label fw-medium">Email</label>
            <input v-model="form.email" type="email" class="form-control" placeholder="you@example.com" required />
          </div>
          <div class="mb-4">
            <label class="form-label fw-medium">Password</label>
            <input v-model="form.password" type="password" class="form-control" placeholder="••••••••" required />
          </div>
          <button class="btn btn-primary w-100" :disabled="loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>Sign In
          </button>
        </form>
        <hr />
        <p class="text-center small text-muted mb-0">
          New here? <router-link to="/register">Create account</router-link>
        </p>
      </div>
    </div>
  </div>`,
  data() { return { form: { email: "", password: "" }, loading: false }; },
  methods: {
    async submit() {
      this.loading = true;
      try {
        const res = await api.post("/api/auth/login", this.form);
        store.user = { id: res.id, email: res.email, role: res.role };
        showToast("Welcome back!");
        const dest = { admin: "/admin/dashboard", company: "/company/dashboard", student: "/student/dashboard" };
        this.$router.push(dest[res.role] || "/");
      } catch (e) { showToast(e.message, "error"); }
      finally { this.loading = false; }
    },
  },
};

// ── Register choose page ───────────────────────────────────────
const RegisterPage = {
  template: `
  <div class="row justify-content-center mt-5">
    <div class="col-md-8 col-lg-6">
      <h3 class="text-center fw-bold mb-4">Create an Account</h3>
      <div class="row g-4">
        <div class="col-md-6">
          <div class="card role-card border-0 shadow-sm p-4 text-center h-100" @click="$router.push('/register/student')">
            <div class="role-icon student-icon mx-auto mb-3"><i class="bi bi-person-graduation"></i></div>
            <h5 class="fw-bold">Student</h5>
            <p class="text-muted small">Register as a student to browse and apply for placement drives.</p>
            <router-link to="/register/student" class="btn btn-outline-primary mt-auto">Register as Student</router-link>
          </div>
        </div>
        <div class="col-md-6">
          <div class="card role-card border-0 shadow-sm p-4 text-center h-100" @click="$router.push('/register/company')">
            <div class="role-icon company-icon mx-auto mb-3"><i class="bi bi-building"></i></div>
            <h5 class="fw-bold">Company</h5>
            <p class="text-muted small">Register your company to create placement drives and hire talent.</p>
            <router-link to="/register/company" class="btn btn-outline-success mt-auto">Register as Company</router-link>
          </div>
        </div>
      </div>
      <p class="text-center small text-muted mt-4">Already have an account? <router-link to="/login">Sign in</router-link></p>
    </div>
  </div>`,
};

// ── Register Student ───────────────────────────────────────────
const RegisterStudentPage = {
  template: `
  <div class="row justify-content-center mt-4">
    <div class="col-md-7 col-lg-6">
      <div class="card auth-card shadow-sm border-0 p-4">
        <div class="text-center mb-4">
          <div class="auth-icon student-color mx-auto mb-3"><i class="bi bi-person-graduation"></i></div>
          <h4 class="fw-bold">Student Registration</h4>
        </div>
        <form @submit.prevent="submit" novalidate>
          <div class="row g-3">
            <div class="col-md-6">
              <label class="form-label fw-medium">Full Name *</label>
              <input v-model="f.name" class="form-control" required minlength="2" placeholder="John Doe" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Email *</label>
              <input v-model="f.email" type="email" class="form-control" required placeholder="you@example.com" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Password *</label>
              <input v-model="f.password" type="password" class="form-control" required minlength="6" placeholder="Min 6 characters" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Confirm Password *</label>
              <input v-model="f.confirm" type="password" class="form-control" required placeholder="Repeat password" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Roll Number *</label>
              <input v-model="f.roll_number" class="form-control" required placeholder="21f3001234" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Department *</label>
              <select v-model="f.department" class="form-select" required>
                <option value="">Select Department</option>
                <option>CSE</option><option>ECE</option><option>EEE</option>
                <option>ME</option><option>CE</option><option>IT</option><option>Other</option>
              </select>
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">CGPA *</label>
              <input v-model="f.cgpa" type="number" step="0.01" min="0" max="10" class="form-control" required placeholder="8.5" />
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">Phone *</label>
              <input v-model="f.phone" class="form-control" required placeholder="9876543210" />
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">Year of Passing *</label>
              <input v-model="f.year_of_passing" type="number" min="2020" max="2035" class="form-control" required placeholder="2025" />
            </div>
          </div>
          <button class="btn btn-primary w-100 mt-4" :disabled="loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>Register
          </button>
        </form>
        <p class="text-center small text-muted mt-3 mb-0">
          Already registered? <router-link to="/login">Sign in</router-link>
        </p>
      </div>
    </div>
  </div>`,
  data() {
    return {
      f: { name:"",email:"",password:"",confirm:"",roll_number:"",department:"",cgpa:"",phone:"",year_of_passing:"" },
      loading: false,
    };
  },
  methods: {
    async submit() {
      if (this.f.password !== this.f.confirm) { showToast("Passwords do not match.", "error"); return; }
      this.loading = true;
      try {
        await api.post("/api/auth/register/student", this.f);
        showToast("Registration successful! You can now log in.");
        this.$router.push("/login");
      } catch (e) { showToast(e.message, "error"); }
      finally { this.loading = false; }
    },
  },
};

// ── Register Company ───────────────────────────────────────────
const RegisterCompanyPage = {
  template: `
  <div class="row justify-content-center mt-4">
    <div class="col-md-7 col-lg-6">
      <div class="card auth-card shadow-sm border-0 p-4">
        <div class="text-center mb-4">
          <div class="auth-icon company-color mx-auto mb-3"><i class="bi bi-building"></i></div>
          <h4 class="fw-bold">Company Registration</h4>
        </div>
        <form @submit.prevent="submit" novalidate>
          <div class="row g-3">
            <div class="col-12">
              <label class="form-label fw-medium">Company Name *</label>
              <input v-model="f.name" class="form-control" required placeholder="Acme Corp" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Email *</label>
              <input v-model="f.email" type="email" class="form-control" required placeholder="hr@company.com" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Website</label>
              <input v-model="f.website" type="url" class="form-control" placeholder="https://company.com" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Password *</label>
              <input v-model="f.password" type="password" class="form-control" required minlength="6" />
            </div>
            <div class="col-md-6">
              <label class="form-label fw-medium">Confirm Password *</label>
              <input v-model="f.confirm" type="password" class="form-control" required />
            </div>
            <div class="col-12">
              <label class="form-label fw-medium">Company Description</label>
              <textarea v-model="f.description" class="form-control" rows="2" placeholder="Brief about your company"></textarea>
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">HR Name *</label>
              <input v-model="f.hr_name" class="form-control" required placeholder="Jane Smith" />
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">HR Email *</label>
              <input v-model="f.hr_email" type="email" class="form-control" required placeholder="jane@company.com" />
            </div>
            <div class="col-md-4">
              <label class="form-label fw-medium">HR Phone *</label>
              <input v-model="f.hr_phone" class="form-control" required placeholder="9876543210" />
            </div>
          </div>
          <button class="btn btn-success w-100 mt-4" :disabled="loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>Submit Registration
          </button>
        </form>
        <p class="text-center small text-muted mt-3 mb-0">
          Already registered? <router-link to="/login">Sign in</router-link>
        </p>
      </div>
    </div>
  </div>`,
  data() {
    return {
      f: { name:"",email:"",password:"",confirm:"",website:"",description:"",hr_name:"",hr_email:"",hr_phone:"" },
      loading: false,
    };
  },
  methods: {
    async submit() {
      if (this.f.password !== this.f.confirm) { showToast("Passwords do not match.", "error"); return; }
      this.loading = true;
      try {
        await api.post("/api/auth/register/company", this.f);
        showToast("Registration submitted! Awaiting admin approval.");
        this.$router.push("/login");
      } catch (e) { showToast(e.message, "error"); }
      finally { this.loading = false; }
    },
  },
};

// ════════════════════════════════════════════════════════════════
//  ADMIN PAGES
// ════════════════════════════════════════════════════════════════

// ── Admin Dashboard ────────────────────────────────────────────
const AdminDashboard = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-speedometer2 me-2 text-primary"></i>Admin Dashboard</h4>
    <div v-if="loading" class="text-center py-5"><div class="spinner-border text-primary"></div></div>
    <template v-else>
      <!-- Stat cards -->
      <div class="row g-3 mb-4">
        <div class="col-6 col-md-3" v-for="s in statCards" :key="s.label">
          <div class="card border-0 shadow-sm stat-card">
            <div class="card-body d-flex align-items-center gap-3">
              <div class="stat-icon" :class="s.bg"><i :class="'bi ' + s.icon + ' text-white'"></i></div>
              <div>
                <div class="fw-bold fs-4">{{ s.value }}</div>
                <div class="text-muted small">{{ s.label }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <!-- Charts -->
      <div class="row g-3 mb-4">
        <div class="col-lg-8">
          <div class="card border-0 shadow-sm p-3">
            <h6 class="fw-semibold mb-3">Applications per Drive (Top 10)</h6>
            <canvas ref="barChart" height="120"></canvas>
          </div>
        </div>
        <div class="col-lg-4">
          <div class="card border-0 shadow-sm p-3">
            <h6 class="fw-semibold mb-3">Application Status</h6>
            <canvas ref="doughnutChart" height="180"></canvas>
          </div>
        </div>
      </div>
      <!-- Recent applications -->
      <div class="card border-0 shadow-sm">
        <div class="card-body">
          <h6 class="fw-semibold mb-3">Recent Applications</h6>
          <div class="table-responsive">
            <table class="table table-hover mb-0">
              <thead><tr><th>Student</th><th>Job</th><th>Company</th><th>Status</th><th>Date</th></tr></thead>
              <tbody>
                <tr v-for="a in data.recent_applications" :key="a.id">
                  <td>{{ a.student_name }}</td>
                  <td>{{ a.job_title }}</td>
                  <td>{{ a.company_name }}</td>
                  <td><span :class="'badge status-'+a.status">{{ fmtStatus(a.status) }}</span></td>
                  <td class="text-muted small">{{ fmtDate(a.application_date) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </template>
  </div>`,
  data() { return { loading: true, data: {} }; },
  computed: {
    statCards() {
      const d = this.data;
      return [
        { label:"Total Students",    value: d.total_students    || 0, icon:"bi-people-fill",       bg:"bg-primary" },
        { label:"Total Companies",   value: d.total_companies   || 0, icon:"bi-building-fill",     bg:"bg-success" },
        { label:"Placement Drives",  value: d.total_drives      || 0, icon:"bi-briefcase-fill",    bg:"bg-info"    },
        { label:"Students Placed",   value: d.placed_students   || 0, icon:"bi-award-fill",        bg:"bg-warning" },
        { label:"Pending Companies", value: d.pending_companies || 0, icon:"bi-hourglass-split",   bg:"bg-danger"  },
        { label:"Pending Drives",    value: d.pending_drives    || 0, icon:"bi-clock-fill",        bg:"bg-secondary"},
        { label:"Total Applications",value: d.total_applications|| 0, icon:"bi-file-earmark-fill", bg:"bg-primary" },
        { label:"Blacklisted Users", value: d.blacklisted_users || 0, icon:"bi-slash-circle-fill", bg:"bg-danger"  },
      ];
    },
  },
  methods: {
    fmtStatus(s) { return s ? s.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase()) : ""; },
    fmtDate(d)   { return d ? d.slice(0,10) : ""; },
    drawCharts() {
      const d = this.data;
      // Bar chart
      const barLabels = (d.drive_chart_data||[]).map(r=>`${r.job_title} (${r.company_name})`);
      const barData   = (d.drive_chart_data||[]).map(r=>r.app_count);
      new Chart(this.$refs.barChart, {
        type:"bar",
        data:{ labels:barLabels, datasets:[{ label:"Applications", data:barData,
          backgroundColor:"rgba(37,99,235,0.7)", borderRadius:6 }]},
        options:{ responsive:true, plugins:{ legend:{ display:false } }, scales:{ x:{ ticks:{ maxRotation:30 } } } },
      });
      // Doughnut
      const dLabels = (d.status_chart_data||[]).map(r=>r.status);
      const dData   = (d.status_chart_data||[]).map(r=>r.count);
      const colors  = ["#6366f1","#0891b2","#f59e0b","#22c55e","#ef4444"];
      new Chart(this.$refs.doughnutChart, {
        type:"doughnut",
        data:{ labels:dLabels, datasets:[{ data:dData, backgroundColor:colors }]},
        options:{ responsive:true, plugins:{ legend:{ position:"bottom" } } },
      });
    },
  },
  async mounted() {
    try { this.data = await api.get("/admin/dashboard"); }
    catch (e) { showToast(e.message,"error"); }
    finally { this.loading = false; }
    this.$nextTick(() => this.drawCharts());
  },
};

// ── Admin Companies ────────────────────────────────────────────
const AdminCompanies = {
  template: `
  <div>
    <div class="d-flex align-items-center justify-content-between mb-4">
      <h4 class="fw-bold mb-0"><i class="bi bi-building me-2 text-primary"></i>Companies</h4>
    </div>
    <!-- Filters -->
    <div class="card border-0 shadow-sm p-3 mb-3">
      <div class="row g-2">
        <div class="col-md-6">
          <input v-model="search" @input="load" class="form-control" placeholder="Search name, email, website…" />
        </div>
        <div class="col-md-3">
          <select v-model="statusFilter" @change="load" class="form-select">
            <option value="all">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
      </div>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-primary"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Company</th><th>HR Contact</th><th>Email</th><th>Status</th><th>Active</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-if="!companies.length"><td colspan="6" class="text-center text-muted py-4">No companies found.</td></tr>
            <tr v-for="c in companies" :key="c.id">
              <td>
                <div class="fw-semibold">{{ c.name }}</div>
                <div class="text-muted small">{{ c.website || '—' }}</div>
              </td>
              <td>{{ c.hr_name }}<br><span class="text-muted small">{{ c.hr_phone }}</span></td>
              <td class="small">{{ c.email }}</td>
              <td><span :class="'badge status-'+c.approval_status">{{ cap(c.approval_status) }}</span></td>
              <td>
                <span :class="c.is_active ? 'badge bg-success' : 'badge bg-danger'">
                  {{ c.is_active ? 'Active' : 'Blacklisted' }}
                </span>
              </td>
              <td>
                <div class="d-flex gap-1 flex-wrap">
                  <button v-if="c.approval_status==='pending'" @click="action('approve',c.id)" class="btn btn-success btn-sm">Approve</button>
                  <button v-if="c.approval_status==='pending'" @click="action('reject',c.id)" class="btn btn-warning btn-sm">Reject</button>
                  <button @click="action('blacklist',c.id)" :class="c.is_active?'btn btn-danger btn-sm':'btn btn-secondary btn-sm'">
                    {{ c.is_active ? 'Blacklist' : 'Unblacklist' }}
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { companies:[], search:"", statusFilter:"all", loading:true }; },
  methods: {
    cap(s){ return s?s.charAt(0).toUpperCase()+s.slice(1):""; },
    async load() {
      this.loading = true;
      try {
        const q = new URLSearchParams({ status:this.statusFilter, q:this.search });
        const res = await api.get(`/admin/companies?${q}`);
        this.companies = res.companies;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
    async action(type, id) {
      try {
        await api.post(`/admin/companies/${id}/${type}`);
        showToast(type==="blacklist"?"Blacklist status toggled.": `Company ${type}d.`);
        this.load();
      } catch(e){ showToast(e.message,"error"); }
    },
  },
  mounted() { this.load(); },
};

// ── Admin Students ─────────────────────────────────────────────
const AdminStudents = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-people me-2 text-primary"></i>Students</h4>
    <div class="card border-0 shadow-sm p-3 mb-3">
      <input v-model="search" @input="load" class="form-control" style="max-width:360px" placeholder="Search name, roll, email…" />
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-primary"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Name</th><th>Roll No.</th><th>Dept</th><th>CGPA</th><th>Batch</th><th>Email</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-if="!students.length"><td colspan="8" class="text-center text-muted py-4">No students found.</td></tr>
            <tr v-for="s in students" :key="s.id">
              <td class="fw-semibold">{{ s.name }}</td>
              <td>{{ s.roll_number }}</td>
              <td>{{ s.department }}</td>
              <td>{{ s.cgpa }}</td>
              <td>{{ s.year_of_passing }}</td>
              <td class="small">{{ s.email }}</td>
              <td><span :class="s.is_active?'badge bg-success':'badge bg-danger'">{{ s.is_active?'Active':'Blacklisted' }}</span></td>
              <td>
                <button @click="blacklist(s.id)" :class="s.is_active?'btn btn-danger btn-sm':'btn btn-secondary btn-sm'">
                  {{ s.is_active ? 'Blacklist' : 'Unblacklist' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { students:[], search:"", loading:true }; },
  methods: {
    async load() {
      this.loading = true;
      try {
        const res = await api.get(`/admin/students?q=${encodeURIComponent(this.search)}`);
        this.students = res.students;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
    async blacklist(id) {
      try {
        await api.post(`/admin/students/${id}/blacklist`);
        showToast("Blacklist status toggled.");
        this.load();
      } catch(e){ showToast(e.message,"error"); }
    },
  },
  mounted() { this.load(); },
};

// ── Admin Drives ───────────────────────────────────────────────
const AdminDrives = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-briefcase me-2 text-primary"></i>Placement Drives</h4>
    <div class="card border-0 shadow-sm p-3 mb-3">
      <select v-model="statusFilter" @change="load" class="form-select" style="max-width:200px">
        <option value="all">All Statuses</option>
        <option value="pending">Pending</option>
        <option value="approved">Approved</option>
        <option value="closed">Closed</option>
      </select>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-primary"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Job Title</th><th>Company</th><th>Package</th><th>Deadline</th><th>Applications</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-if="!drives.length"><td colspan="7" class="text-center text-muted py-4">No drives found.</td></tr>
            <tr v-for="d in drives" :key="d.id">
              <td>
                <div class="fw-semibold">{{ d.job_title }}</div>
                <div class="text-muted small text-truncate" style="max-width:200px">{{ d.job_description }}</div>
              </td>
              <td>{{ d.company_name }}</td>
              <td>₹{{ d.package_lpa }} LPA</td>
              <td class="small">{{ d.application_deadline }}</td>
              <td><span class="badge bg-primary rounded-pill">{{ d.app_count }}</span></td>
              <td><span :class="'badge status-'+d.status">{{ cap(d.status) }}</span></td>
              <td>
                <div class="d-flex gap-1">
                  <button v-if="d.status==='pending'" @click="action('approve',d.id)" class="btn btn-success btn-sm">Approve</button>
                  <button v-if="d.status==='pending'" @click="action('reject',d.id)" class="btn btn-warning btn-sm">Reject</button>
                  <span v-if="d.status!=='pending'" class="text-muted small">—</span>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { drives:[], statusFilter:"all", loading:true }; },
  methods: {
    cap(s){ return s?s.charAt(0).toUpperCase()+s.slice(1):""; },
    async load() {
      this.loading = true;
      try {
        const res = await api.get(`/admin/drives?status=${this.statusFilter}`);
        this.drives = res.drives;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
    async action(type, id) {
      try {
        await api.post(`/admin/drives/${id}/${type}`);
        showToast(`Drive ${type}d.`);
        this.load();
      } catch(e){ showToast(e.message,"error"); }
    },
  },
  mounted() { this.load(); },
};

// ── Admin Applications ─────────────────────────────────────────
const AdminApplications = {
  template: `
  <div>
    <div class="d-flex align-items-center justify-content-between mb-4">
      <h4 class="fw-bold mb-0"><i class="bi bi-file-earmark-text me-2 text-primary"></i>All Applications</h4>
      <a :href="'/admin/applications/export?status='+statusFilter" class="btn btn-outline-primary btn-sm">
        <i class="bi bi-download me-1"></i>Export CSV
      </a>
    </div>
    <div class="card border-0 shadow-sm p-3 mb-3">
      <select v-model="statusFilter" @change="load" class="form-select" style="max-width:200px">
        <option value="all">All Statuses</option>
        <option value="applied">Applied</option>
        <option value="in_progress">In Progress</option>
        <option value="shortlisted">Shortlisted</option>
        <option value="selected">Selected</option>
        <option value="rejected">Rejected</option>
      </select>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-primary"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Student</th><th>Roll No.</th><th>Job Title</th><th>Company</th><th>Status</th><th>Applied On</th></tr></thead>
          <tbody>
            <tr v-if="!applications.length"><td colspan="6" class="text-center text-muted py-4">No applications found.</td></tr>
            <tr v-for="a in applications" :key="a.id">
              <td class="fw-semibold">{{ a.student_name }}</td>
              <td>{{ a.roll_number }}</td>
              <td>{{ a.job_title }}</td>
              <td>{{ a.company_name }}</td>
              <td><span :class="'badge status-'+a.status">{{ fmtStatus(a.status) }}</span></td>
              <td class="text-muted small">{{ a.application_date ? a.application_date.slice(0,10) : '' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { applications:[], statusFilter:"all", loading:true }; },
  methods: {
    fmtStatus(s){ return s?s.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase()):""; },
    async load() {
      this.loading = true;
      try {
        const res = await api.get(`/admin/applications?status=${this.statusFilter}`);
        this.applications = res.applications;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
  },
  mounted() { this.load(); },
};

// ════════════════════════════════════════════════════════════════
//  COMPANY PAGES
// ════════════════════════════════════════════════════════════════

// ── Company Dashboard ──────────────────────────────────────────
const CompanyDashboard = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-speedometer2 me-2 text-success"></i>Company Dashboard</h4>
    <div v-if="loading" class="text-center py-5"><div class="spinner-border text-success"></div></div>
    <template v-else>
      <div class="row g-3 mb-4">
        <div class="col-6 col-md-3" v-for="s in statCards" :key="s.label">
          <div class="card border-0 shadow-sm stat-card">
            <div class="card-body d-flex align-items-center gap-3">
              <div class="stat-icon" :class="s.bg"><i :class="'bi '+s.icon+' text-white'"></i></div>
              <div>
                <div class="fw-bold fs-4">{{ s.value }}</div>
                <div class="text-muted small">{{ s.label }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="row g-3 mb-4">
        <div class="col-lg-7">
          <div class="card border-0 shadow-sm p-3">
            <h6 class="fw-semibold mb-3">Applicants per Drive</h6>
            <canvas ref="barChart" height="150"></canvas>
          </div>
        </div>
        <div class="col-lg-5">
          <div class="card border-0 shadow-sm p-3">
            <h6 class="fw-semibold mb-2">Company Info</h6>
            <dl class="mb-0 small">
              <dt class="text-muted">Name</dt><dd>{{ data.company && data.company.name }}</dd>
              <dt class="text-muted">HR</dt><dd>{{ data.company && data.company.hr_name }} · {{ data.company && data.company.hr_phone }}</dd>
              <dt class="text-muted">Website</dt><dd>{{ data.company && data.company.website || '—' }}</dd>
            </dl>
          </div>
        </div>
      </div>
      <div class="card border-0 shadow-sm">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h6 class="fw-semibold mb-0">Recent Drives</h6>
            <router-link to="/company/drives" class="btn btn-outline-success btn-sm">View All</router-link>
          </div>
          <div class="table-responsive">
            <table class="table table-hover mb-0">
              <thead><tr><th>Title</th><th>Package</th><th>Deadline</th><th>Apps</th><th>Status</th></tr></thead>
              <tbody>
                <tr v-for="d in data.recent_drives" :key="d.id">
                  <td class="fw-semibold">{{ d.job_title }}</td>
                  <td>₹{{ d.package_lpa }} LPA</td>
                  <td class="small">{{ d.application_deadline }}</td>
                  <td><span class="badge bg-primary rounded-pill">{{ d.app_count }}</span></td>
                  <td><span :class="'badge status-'+d.status">{{ cap(d.status) }}</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </template>
  </div>`,
  data() { return { loading:true, data:{} }; },
  computed: {
    statCards() {
      const d = this.data;
      return [
        { label:"Total Drives",      value: d.total_drives      ||0, icon:"bi-briefcase-fill",  bg:"bg-success"   },
        { label:"Active Drives",     value: d.active_drives     ||0, icon:"bi-play-circle-fill",bg:"bg-info"      },
        { label:"Total Applications",value: d.total_applications||0, icon:"bi-people-fill",     bg:"bg-primary"   },
        { label:"Students Selected", value: d.selected_count    ||0, icon:"bi-award-fill",      bg:"bg-warning"   },
      ];
    },
  },
  methods: {
    cap(s){ return s?s.charAt(0).toUpperCase()+s.slice(1):""; },
    drawChart() {
      const labels = (this.data.chart_data||[]).map(r=>r.job_title);
      const values = (this.data.chart_data||[]).map(r=>r.app_count);
      new Chart(this.$refs.barChart, {
        type:"bar",
        data:{ labels, datasets:[{ label:"Applications", data:values, backgroundColor:"rgba(34,197,94,0.7)", borderRadius:6 }]},
        options:{ responsive:true, plugins:{ legend:{ display:false } } },
      });
    },
  },
  async mounted() {
    try { this.data = await api.get("/company/dashboard"); }
    catch(e){ showToast(e.message,"error"); }
    finally { this.loading = false; }
    this.$nextTick(() => this.drawChart());
  },
};

// ── Company Profile ────────────────────────────────────────────
const CompanyProfile = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-building me-2 text-success"></i>Company Profile</h4>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-success"></div></div>
    <div v-else class="card border-0 shadow-sm p-4" style="max-width:600px">
      <form @submit.prevent="save" novalidate>
        <div class="row g-3">
          <div class="col-12">
            <label class="form-label fw-medium">Company Name *</label>
            <input v-model="f.name" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Website</label>
            <input v-model="f.website" type="url" class="form-control" />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">HR Name *</label>
            <input v-model="f.hr_name" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">HR Email *</label>
            <input v-model="f.hr_email" type="email" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">HR Phone *</label>
            <input v-model="f.hr_phone" class="form-control" required />
          </div>
          <div class="col-12">
            <label class="form-label fw-medium">Description</label>
            <textarea v-model="f.description" class="form-control" rows="3"></textarea>
          </div>
        </div>
        <button class="btn btn-success mt-4" :disabled="saving">
          <span v-if="saving" class="spinner-border spinner-border-sm me-2"></span>Save Changes
        </button>
      </form>
    </div>
  </div>`,
  data() { return { f:{}, loading:true, saving:false }; },
  methods: {
    async save() {
      this.saving = true;
      try { await api.put("/company/profile", this.f); showToast("Profile updated!"); }
      catch(e){ showToast(e.message,"error"); }
      finally { this.saving = false; }
    },
  },
  async mounted() {
    try { const r = await api.get("/company/profile"); Object.assign(this.f, r.company); }
    catch(e){ showToast(e.message,"error"); }
    finally { this.loading = false; }
  },
};

// ── Company Drives ─────────────────────────────────────────────
const CompanyDrives = {
  template: `
  <div>
    <div class="d-flex justify-content-between align-items-center mb-4">
      <h4 class="fw-bold mb-0"><i class="bi bi-briefcase me-2 text-success"></i>My Placement Drives</h4>
      <router-link to="/company/drives/create" class="btn btn-success btn-sm">
        <i class="bi bi-plus-lg me-1"></i>New Drive
      </router-link>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-success"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Title</th><th>Package</th><th>Deadline</th><th>Apps</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-if="!drives.length"><td colspan="6" class="text-center text-muted py-4">No drives yet. <router-link to="/company/drives/create">Create one</router-link>.</td></tr>
            <tr v-for="d in drives" :key="d.id">
              <td>
                <div class="fw-semibold">{{ d.job_title }}</div>
                <div class="text-muted small">Depts: {{ d.eligible_departments }} · Min CGPA: {{ d.min_cgpa || 'Any' }}</div>
              </td>
              <td>₹{{ d.package_lpa }} LPA</td>
              <td class="small">{{ d.application_deadline }}</td>
              <td><span class="badge bg-primary rounded-pill">{{ d.app_count }}</span></td>
              <td><span :class="'badge status-'+d.status">{{ cap(d.status) }}</span></td>
              <td>
                <div class="d-flex gap-1 flex-wrap">
                  <router-link :to="'/company/drives/'+d.id+'/applications'" class="btn btn-outline-primary btn-sm">Applicants</router-link>
                  <router-link :to="'/company/drives/'+d.id+'/edit'" class="btn btn-outline-secondary btn-sm">Edit</router-link>
                  <button v-if="d.status!=='closed'" @click="close(d.id)" class="btn btn-outline-danger btn-sm">Close</button>
                  <a :href="'/company/drives/'+d.id+'/export-csv'" class="btn btn-outline-success btn-sm">CSV</a>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { drives:[], loading:true }; },
  methods: {
    cap(s){ return s?s.charAt(0).toUpperCase()+s.slice(1):""; },
    async load() {
      this.loading = true;
      try { const r = await api.get("/company/drives"); this.drives = r.drives; }
      catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
    async close(id) {
      if (!confirm("Close this drive? Students can no longer apply.")) return;
      try { await api.post(`/company/drives/${id}/close`); showToast("Drive closed."); this.load(); }
      catch(e){ showToast(e.message,"error"); }
    },
  },
  mounted() { this.load(); },
};

// ── Company Create / Edit Drive ────────────────────────────────
const CompanyDriveForm = {
  props: ["driveId"],
  template: `
  <div>
    <h4 class="fw-bold mb-4">
      <i class="bi bi-briefcase me-2 text-success"></i>{{ isEdit ? 'Edit Drive' : 'Create Placement Drive' }}
    </h4>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-success"></div></div>
    <div v-else class="card border-0 shadow-sm p-4" style="max-width:700px">
      <form @submit.prevent="save" novalidate>
        <div class="row g-3">
          <div class="col-12">
            <label class="form-label fw-medium">Job Title *</label>
            <input v-model="f.job_title" class="form-control" required placeholder="Software Engineer" />
          </div>
          <div class="col-12">
            <label class="form-label fw-medium">Job Description *</label>
            <textarea v-model="f.job_description" class="form-control" rows="4" required placeholder="Role and responsibilities…"></textarea>
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">Package (LPA) *</label>
            <input v-model="f.package_lpa" type="number" step="0.1" min="0" class="form-control" required placeholder="12.5" />
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">Application Deadline *</label>
            <input v-model="f.application_deadline" type="date" class="form-control" required />
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">Min CGPA</label>
            <input v-model="f.min_cgpa" type="number" step="0.1" min="0" max="10" class="form-control" placeholder="0 = any" />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Eligible Departments</label>
            <input v-model="f.eligible_departments" class="form-control" placeholder="All  OR  CSE,ECE,IT" />
            <div class="form-text">Comma-separated or "All"</div>
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Eligible Batch Years</label>
            <input v-model="f.eligible_year" class="form-control" placeholder="All  OR  2025,2026" />
            <div class="form-text">Comma-separated or "All"</div>
          </div>
          <div class="col-12">
            <label class="form-label fw-medium">Eligibility Criteria (free text)</label>
            <textarea v-model="f.eligibility_criteria" class="form-control" rows="2" placeholder="Any additional criteria for candidates…"></textarea>
          </div>
        </div>
        <div class="d-flex gap-2 mt-4">
          <button class="btn btn-success" :disabled="saving">
            <span v-if="saving" class="spinner-border spinner-border-sm me-2"></span>
            {{ isEdit ? 'Update Drive' : 'Create Drive' }}
          </button>
          <router-link to="/company/drives" class="btn btn-outline-secondary">Cancel</router-link>
        </div>
      </form>
    </div>
  </div>`,
  data() {
    return {
      f: { job_title:"",job_description:"",package_lpa:"",application_deadline:"",
           min_cgpa:"",eligible_departments:"All",eligible_year:"All",eligibility_criteria:"" },
      loading: false, saving: false,
    };
  },
  computed: {
    isEdit() { return !!this.driveId; },
  },
  methods: {
    async save() {
      this.saving = true;
      try {
        if (this.isEdit) {
          await api.put(`/company/drives/${this.driveId}`, this.f);
          showToast("Drive updated!");
        } else {
          await api.post("/company/drives", this.f);
          showToast("Drive created! Awaiting admin approval.");
        }
        this.$router.push("/company/drives");
      } catch(e){ showToast(e.message,"error"); }
      finally { this.saving = false; }
    },
  },
  async mounted() {
    if (this.isEdit) {
      this.loading = true;
      try {
        const r = await api.get(`/company/drives/${this.driveId}/applications`);
        const d = r.drive;
        Object.assign(this.f, {
          job_title: d.job_title, job_description: d.job_description,
          package_lpa: d.package_lpa, application_deadline: d.application_deadline,
          min_cgpa: d.min_cgpa, eligible_departments: d.eligible_departments,
          eligible_year: d.eligible_year, eligibility_criteria: d.eligibility_criteria,
        });
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    }
  },
};

// ── Company Applications ───────────────────────────────────────
const CompanyApplications = {
  props: ["driveId"],
  template: `
  <div>
    <div class="d-flex align-items-center justify-content-between mb-4">
      <div>
        <router-link to="/company/drives" class="btn btn-link text-decoration-none ps-0">
          <i class="bi bi-arrow-left me-1"></i>Back to Drives
        </router-link>
        <h4 class="fw-bold mb-0 mt-1">
          <i class="bi bi-people me-2 text-success"></i>
          Applicants — {{ drive.job_title }}
        </h4>
      </div>
      <a :href="'/company/drives/'+driveId+'/export-csv'" class="btn btn-outline-success btn-sm">
        <i class="bi bi-download me-1"></i>Export CSV
      </a>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-success"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead>
            <tr><th>Name</th><th>Roll No.</th><th>Dept</th><th>CGPA</th><th>Email</th><th>Resume</th><th>Status</th><th>Interview Date</th><th>Actions</th></tr>
          </thead>
          <tbody>
            <tr v-if="!applications.length"><td colspan="9" class="text-center text-muted py-4">No applicants yet.</td></tr>
            <tr v-for="a in applications" :key="a.id">
              <td class="fw-semibold">{{ a.student_name }}</td>
              <td>{{ a.roll_number }}</td>
              <td>{{ a.department }}</td>
              <td>{{ a.cgpa }}</td>
              <td class="small">{{ a.email }}</td>
              <td>
                <a v-if="a.resume_path"
                   :href="'/static/' + a.resume_path"
                   target="_blank"
                   class="btn btn-outline-primary btn-sm"
                   title="Download Resume">
                  <i class="bi bi-file-earmark-arrow-down me-1"></i>Resume
                </a>
                <span v-else class="text-muted small">—</span>
              </td>
              <td><span :class="'badge status-'+a.status">{{ fmtStatus(a.status) }}</span></td>
              <td class="small">{{ a.interview_date || '—' }}</td>
              <td>
                <!-- Status update inline -->
                <div v-if="editing===a.id" class="d-flex flex-column gap-1" style="min-width:220px">
                  <select v-model="editForm.status" class="form-select form-select-sm">
                    <option value="in_progress">In Progress</option>
                    <option value="shortlisted">Shortlisted</option>
                    <option value="selected">Selected</option>
                    <option value="rejected">Rejected</option>
                  </select>
                  <input v-model="editForm.round_details"
                         class="form-control form-control-sm" placeholder="Round / notes (optional)" />
                  <label class="form-label mb-0 small text-muted">Interview Date</label>
                  <input v-model="editForm.interview_date"
                         type="date" class="form-control form-control-sm" />
                  <div class="d-flex gap-1 mt-1">
                    <button @click="saveStatus(a.id)" class="btn btn-success btn-sm flex-fill">Save</button>
                    <button @click="editing=null" class="btn btn-outline-secondary btn-sm">✕</button>
                  </div>
                </div>
                <button v-else @click="startEdit(a)" class="btn btn-outline-primary btn-sm">Update</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { drive:{}, applications:[], loading:true, editing:null, editForm:{status:"shortlisted",round_details:"",interview_date:""} }; },
  methods: {
    fmtStatus(s){ return s?s.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase()):""; },
    startEdit(a) {
      this.editing = a.id;
      this.editForm = { status: a.status!=="applied" ? a.status : "shortlisted", round_details: a.round_details||"", interview_date: a.interview_date||"" };
    },
    async saveStatus(id) {
      try {
        await api.put(`/company/applications/${id}`, this.editForm);
        showToast("Status updated.");
        this.editing = null;
        this.load();
      } catch(e){ showToast(e.message,"error"); }
    },
    async load() {
      this.loading = true;
      try {
        const r = await api.get(`/company/drives/${this.driveId}/applications`);
        this.drive = r.drive;
        this.applications = r.applications;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
  },
  mounted() { this.load(); },
};

// ════════════════════════════════════════════════════════════════
//  STUDENT PAGES
// ════════════════════════════════════════════════════════════════

// ── Student Dashboard ──────────────────────────────────────────
const StudentDashboard = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-speedometer2 me-2 text-info"></i>Student Dashboard</h4>
    <div v-if="loading" class="text-center py-5"><div class="spinner-border text-info"></div></div>
    <template v-else>
      <!-- Stats -->
      <div class="row g-3 mb-4">
        <div class="col-6 col-md-3" v-for="s in statCards" :key="s.label">
          <div class="card border-0 shadow-sm stat-card">
            <div class="card-body d-flex align-items-center gap-3">
              <div class="stat-icon" :class="s.bg"><i :class="'bi '+s.icon+' text-white'"></i></div>
              <div>
                <div class="fw-bold fs-4">{{ s.value }}</div>
                <div class="text-muted small">{{ s.label }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <!-- Student info card -->
      <div class="row g-3 mb-4" v-if="data.student">
        <div class="col-md-4">
          <div class="card border-0 shadow-sm p-3 h-100">
            <h6 class="fw-semibold mb-3">My Profile</h6>
            <dl class="mb-0 small">
              <dt class="text-muted">Name</dt><dd>{{ data.student.name }}</dd>
              <dt class="text-muted">Roll No.</dt><dd>{{ data.student.roll_number }}</dd>
              <dt class="text-muted">Department</dt><dd>{{ data.student.department }}</dd>
              <dt class="text-muted">CGPA</dt><dd>{{ data.student.cgpa }}</dd>
              <dt class="text-muted">Batch</dt><dd>{{ data.student.year_of_passing }}</dd>
            </dl>
            <router-link to="/student/profile" class="btn btn-outline-info btn-sm mt-3">Edit Profile</router-link>
          </div>
        </div>
        <div class="col-md-8">
          <div class="card border-0 shadow-sm p-3">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h6 class="fw-semibold mb-0">Latest Available Drives</h6>
              <router-link to="/student/drives" class="btn btn-outline-info btn-sm">Browse All</router-link>
            </div>
            <div v-if="!data.available_drives || !data.available_drives.length" class="text-muted small">No drives available.</div>
            <div v-for="d in data.available_drives" :key="d.id" class="border rounded p-2 mb-2">
              <div class="d-flex justify-content-between align-items-start">
                <div>
                  <div class="fw-semibold">{{ d.job_title }}</div>
                  <div class="text-muted small">{{ d.company_name }} · ₹{{ d.package_lpa }} LPA</div>
                </div>
                <span :class="d.applied ? 'badge bg-secondary' : 'badge bg-success'">
                  {{ d.applied ? 'Applied' : 'Open' }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
      <!-- Recent applications -->
      <div class="card border-0 shadow-sm">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h6 class="fw-semibold mb-0">Recent Applications</h6>
            <router-link to="/student/history" class="btn btn-outline-secondary btn-sm">Full History</router-link>
          </div>
          <div v-if="!data.my_applications || !data.my_applications.length" class="text-muted small">No applications yet.</div>
          <div v-for="a in data.my_applications" :key="a.id" class="border rounded p-2 mb-2 d-flex justify-content-between align-items-center">
            <div>
              <div class="fw-semibold small">{{ a.job_title }}</div>
              <div class="text-muted small">{{ a.company_name }} · ₹{{ a.package_lpa }} LPA</div>
            </div>
            <span :class="'badge status-'+a.status">{{ fmtStatus(a.status) }}</span>
          </div>
        </div>
      </div>
    </template>
  </div>`,
  data() { return { loading:true, data:{} }; },
  computed: {
    statCards() {
      const s = this.data.stats || {};
      return [
        { label:"Applied",    value: s.total_applied ||0, icon:"bi-send-fill",        bg:"bg-primary" },
        { label:"In Progress",value: s.in_progress   ||0, icon:"bi-arrow-repeat",     bg:"bg-info"    },
        { label:"Shortlisted",value: s.shortlisted   ||0, icon:"bi-star-fill",        bg:"bg-warning" },
        { label:"Selected",   value: s.selected      ||0, icon:"bi-award-fill",       bg:"bg-success" },
      ];
    },
  },
  methods: {
    fmtStatus(s){ return s?s.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase()):""; },
  },
  async mounted() {
    try { this.data = await api.get("/student/dashboard"); }
    catch(e){ showToast(e.message,"error"); }
    finally { this.loading = false; }
  },
};

// ── Student Browse Drives ──────────────────────────────────────
const StudentDrives = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-briefcase me-2 text-info"></i>Browse Placement Drives</h4>
    <div class="card border-0 shadow-sm p-3 mb-3">
      <input v-model="search" @input="load" class="form-control" placeholder="Search job title, company, description…" />
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-info"></div></div>
    <div v-else>
      <div v-if="!drives.length" class="text-center text-muted py-5">No drives found.</div>
      <div v-for="d in drives" :key="d.id" class="card border-0 shadow-sm mb-3">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-start flex-wrap gap-2">
            <div>
              <h5 class="fw-bold mb-1">{{ d.job_title }}</h5>
              <div class="text-muted small mb-2">
                <i class="bi bi-building me-1"></i>{{ d.company_name }}
                <span class="mx-2">·</span>
                <i class="bi bi-currency-rupee"></i>{{ d.package_lpa }} LPA
                <span class="mx-2">·</span>
                <i class="bi bi-calendar me-1"></i>Deadline: {{ d.application_deadline }}
              </div>
              <div class="small text-muted mb-2">
                Depts: {{ d.eligible_departments }} · Min CGPA: {{ d.min_cgpa || 'Any' }} · Batch: {{ d.eligible_year }}
              </div>
              <p class="small mb-2" style="max-width:600px">{{ d.job_description }}</p>
            </div>
            <div class="d-flex flex-column align-items-end gap-2">
              <!-- Applied badge -->
              <span v-if="d.applied" class="badge bg-secondary">Already Applied</span>
              <!-- Deadline passed -->
              <span v-else-if="d.deadline_passed" class="badge bg-dark">Deadline Passed</span>
              <!-- Eligibility badge -->
              <template v-else>
                <span v-if="d.eligibility_status==='eligible'" class="badge bg-success">✓ Eligible</span>
                <span v-else-if="d.eligibility_status==='ineligible'" class="badge bg-danger" :title="d.eligibility_reason">
                  ✗ Not Eligible
                </span>
                <div v-if="d.eligibility_status==='ineligible'" class="text-danger small mt-1">{{ d.eligibility_reason }}</div>
                <button v-if="d.eligibility_status==='eligible'" @click="apply(d.id)"
                        class="btn btn-info btn-sm text-white" :disabled="applying===d.id">
                  <span v-if="applying===d.id" class="spinner-border spinner-border-sm me-1"></span>Apply
                </button>
              </template>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>`,
  data() { return { drives:[], search:"", loading:true, applying:null }; },
  methods: {
    async load() {
      this.loading = true;
      try {
        const r = await api.get(`/student/drives?q=${encodeURIComponent(this.search)}`);
        this.drives = r.drives;
      } catch(e){ showToast(e.message,"error"); }
      finally { this.loading = false; }
    },
    async apply(id) {
      this.applying = id;
      try {
        await api.post(`/student/drives/${id}/apply`);
        showToast("Application submitted!");
        this.load();
      } catch(e){ showToast(e.message,"error"); }
      finally { this.applying = null; }
    },
  },
  mounted() { this.load(); },
};

// ── Student Profile ────────────────────────────────────────────
const StudentProfile = {
  template: `
  <div>
    <h4 class="fw-bold mb-4"><i class="bi bi-person-circle me-2 text-info"></i>My Profile</h4>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-info"></div></div>
    <div v-else class="card border-0 shadow-sm p-4" style="max-width:640px">
      <form @submit.prevent="save" enctype="multipart/form-data" novalidate>
        <div class="row g-3">
          <div class="col-12 text-muted small">Email: <strong>{{ email }}</strong></div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Full Name *</label>
            <input v-model="f.name" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Roll Number *</label>
            <input v-model="f.roll_number" class="form-control" required />
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Department *</label>
            <select v-model="f.department" class="form-select" required>
              <option>CSE</option><option>ECE</option><option>EEE</option>
              <option>ME</option><option>CE</option><option>IT</option><option>Other</option>
            </select>
          </div>
          <div class="col-md-6">
            <label class="form-label fw-medium">Phone *</label>
            <input v-model="f.phone" class="form-control" required />
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">CGPA *</label>
            <input v-model="f.cgpa" type="number" step="0.01" min="0" max="10" class="form-control" required />
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">Year of Passing *</label>
            <input v-model="f.year_of_passing" type="number" min="2020" max="2035" class="form-control" required />
          </div>
          <div class="col-md-4">
            <label class="form-label fw-medium">Resume (PDF/DOC)</label>
            <input type="file" ref="resumeFile" class="form-control" accept=".pdf,.doc,.docx" />
          </div>
          <div v-if="f.resume_path" class="col-12">
            <div class="text-muted small">
              <i class="bi bi-file-earmark-text me-1"></i>Current: {{ f.resume_path.split('/').pop() }}
            </div>
          </div>
        </div>
        <button class="btn btn-info text-white mt-4" :disabled="saving">
          <span v-if="saving" class="spinner-border spinner-border-sm me-2"></span>Save Changes
        </button>
      </form>
    </div>
  </div>`,
  data() { return { f:{}, email:"", loading:true, saving:false }; },
  methods: {
    async save() {
      this.saving = true;
      try {
        const formData = new FormData();
        Object.entries(this.f).forEach(([k,v]) => { if (v != null) formData.append(k, v); });
        const file = this.$refs.resumeFile?.files[0];
        if (file) formData.append("resume", file);
        await api.upload("/student/profile", formData);
        showToast("Profile updated!");
      } catch(e){ showToast(e.message,"error"); }
      finally { this.saving = false; }
    },
  },
  async mounted() {
    try {
      const r = await api.get("/student/profile");
      Object.assign(this.f, r.student);
      this.email = r.email;
    } catch(e){ showToast(e.message,"error"); }
    finally { this.loading = false; }
  },
};

// ── Student History ────────────────────────────────────────────
const StudentHistory = {
  template: `
  <div>
    <div class="d-flex justify-content-between align-items-center mb-4">
      <h4 class="fw-bold mb-0"><i class="bi bi-clock-history me-2 text-info"></i>Placement History</h4>
      <a href="/student/export-applications" class="btn btn-outline-info btn-sm">
        <i class="bi bi-download me-1"></i>Download CSV
      </a>
    </div>
    <div v-if="loading" class="text-center py-4"><div class="spinner-border text-info"></div></div>
    <div v-else class="card border-0 shadow-sm">
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead><tr><th>Job Title</th><th>Company</th><th>Package</th><th>Status</th><th>Applied On</th><th>Deadline</th></tr></thead>
          <tbody>
            <tr v-if="!applications.length"><td colspan="6" class="text-center text-muted py-4">No applications yet.</td></tr>
            <tr v-for="a in applications" :key="a.id">
              <td class="fw-semibold">{{ a.job_title }}</td>
              <td>{{ a.company_name }}</td>
              <td>₹{{ a.package_lpa }} LPA</td>
              <td><span :class="'badge status-'+a.status">{{ fmtStatus(a.status) }}</span></td>
              <td class="small text-muted">{{ a.application_date ? a.application_date.slice(0,10) : '' }}</td>
              <td class="small text-muted">{{ a.application_deadline }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>`,
  data() { return { applications:[], loading:true, _pollTimer:null }; },
  methods: {
    fmtStatus(s){ return s?s.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase()):""; },
  },
  async mounted() {
    try {
      const r = await api.get("/student/history");
      this.applications = r.applications;
    } catch(e){ showToast(e.message,"error"); }
    finally { this.loading = false; }
  },
  unmounted() {},
};

// ════════════════════════════════════════════════════════════════
//  ROUTER & APP SETUP
// ════════════════════════════════════════════════════════════════

const { createRouter, createWebHistory } = VueRouter;

const routes = [
  // Public
  { path: "/",                    redirect: "/login" },
  { path: "/login",               component: LoginPage },
  { path: "/register",            component: RegisterPage },
  { path: "/register/student",    component: RegisterStudentPage },
  { path: "/register/company",    component: RegisterCompanyPage },

  // Admin
  { path: "/admin/dashboard",     component: AdminDashboard,    meta: { role: "admin" } },
  { path: "/admin/companies",     component: AdminCompanies,    meta: { role: "admin" } },
  { path: "/admin/students",      component: AdminStudents,     meta: { role: "admin" } },
  { path: "/admin/drives",        component: AdminDrives,       meta: { role: "admin" } },
  { path: "/admin/applications",  component: AdminApplications, meta: { role: "admin" } },

  // Company
  { path: "/company/dashboard",                           component: CompanyDashboard,   meta: { role: "company" } },
  { path: "/company/profile",                             component: CompanyProfile,     meta: { role: "company" } },
  { path: "/company/drives",                              component: CompanyDrives,      meta: { role: "company" } },
  { path: "/company/drives/create",                       component: CompanyDriveForm,   meta: { role: "company" } },
  { path: "/company/drives/:driveId/edit",                component: CompanyDriveForm,   meta: { role: "company" }, props: true },
  { path: "/company/drives/:driveId/applications",        component: CompanyApplications,meta: { role: "company" }, props: true },

  // Student
  { path: "/student/dashboard",   component: StudentDashboard, meta: { role: "student" } },
  { path: "/student/drives",      component: StudentDrives,    meta: { role: "student" } },
  { path: "/student/profile",     component: StudentProfile,   meta: { role: "student" } },
  { path: "/student/history",     component: StudentHistory,   meta: { role: "student" } },

  // Fallback
  { path: "/:pathMatch(.*)*",     redirect: "/login" },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() { return { top: 0 }; },
});

// Navigation guard — check auth and role
router.beforeEach(async (to) => {
  // Resolve current user once on first navigation
  if (!store.ready) {
    try {
      const res = await fetch("/api/auth/me", { credentials: "same-origin" });
      const data = await res.json();
      if (data.authenticated) {
        store.user = { id: data.id, email: data.email, role: data.role };
      }
    } catch (_) {}
    store.ready = true;
  }

  const publicRoutes = ["/login", "/register", "/register/student", "/register/company"];
  if (publicRoutes.includes(to.path)) {
    // Already logged in → redirect to their dashboard
    if (store.user) {
      const dest = { admin: "/admin/dashboard", company: "/company/dashboard", student: "/student/dashboard" };
      return { path: dest[store.user.role] };
    }
    return true;
  }

  // Protected route — must be logged in
  if (!store.user) return { path: "/login" };

  // Role check
  if (to.meta?.role && to.meta.role !== store.user.role) {
    const dest = { admin: "/admin/dashboard", company: "/company/dashboard", student: "/student/dashboard" };
    return { path: dest[store.user.role] };
  }

  return true;
});

// ── Root App component ─────────────────────────────────────────
const App = {
  components: { AppNavbar, AppToast },
  template: `
  <div>
    <AppNavbar />
    <AppToast />
    <main class="container py-4">
      <router-view />
    </main>
    <footer class="mt-auto border-top">
      <div class="container py-3">
        <div class="row align-items-center">
          <div class="col-md-6 text-center text-md-start">
            <span class="text-muted small">PlaceConnect &copy; 2026. Campus Placement Management System.</span>
          </div>
          <div class="col-md-6 text-center text-md-end">
            <span class="text-muted small">Built with Flask, Vue.js &amp; Bootstrap 5</span>
          </div>
        </div>
      </div>
    </footer>
  </div>`,
};

// Mount
const { createApp } = Vue;
createApp(App).use(router).mount("#app");
