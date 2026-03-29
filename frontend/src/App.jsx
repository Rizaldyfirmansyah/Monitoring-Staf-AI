import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Camera, UserPlus, Users, ClipboardList, RefreshCw, Download } from 'lucide-react';
import { format } from 'date-fns';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

function App() {
  const [employees, setEmployees] = useState([]);
  const [logs, setLogs] = useState([]);
  const [statuses, setStatuses] = useState([]);
  const [name, setName] = useState('');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [reportStart, setReportStart] = useState('');
  const [reportEnd, setReportEnd] = useState('');

  const toLocalInputValue = (date) => {
    const pad = (n) => String(n).padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
  };

  const toIsoFromLocalInput = (value) => {
    if (!value) return '';
    const dt = new Date(value);
    return dt.toISOString();
  };

  const fetchEmployees = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/employees`);
      setEmployees(response.data);
    } catch (error) {
      console.error('Error fetching employees:', error);
    }
  };

  const fetchLogs = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/logs`);
      setLogs(response.data);
    } catch (error) {
      console.error('Error fetching logs:', error);
    }
  };

  const fetchStatus = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/status`);
      setStatuses(response.data);
    } catch (error) {
      console.error('Error fetching status:', error);
    }
  };

  useEffect(() => {
    const now = new Date();
    const startOfDay = new Date(now);
    startOfDay.setHours(0, 0, 0, 0);
    setReportStart(toLocalInputValue(startOfDay));
    setReportEnd(toLocalInputValue(now));

    fetchEmployees();
    fetchLogs();
    fetchStatus();
    const logsInterval = setInterval(fetchLogs, 5000);
    const statusInterval = setInterval(fetchStatus, 2000);
    return () => {
      clearInterval(logsInterval);
      clearInterval(statusInterval);
    };
  }, []);

  const handleRegister = async (e) => {
    e.preventDefault();
    if (!name || !file) return;

    setLoading(true);
    const formData = new FormData();
    formData.append('name', name);
    formData.append('file', file);

    try {
      await axios.post(`${API_BASE_URL}/register`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setName('');
      setFile(null);
      fetchEmployees();
      alert('Karyawan berhasil didaftarkan!');
    } catch (error) {
      console.error('Error registering employee:', error);
      alert('Gagal mendaftarkan karyawan.');
    } finally {
      setLoading(false);
    }
  };

  const getStatusLabel = (status) => {
    if (status === 'in_room' || status === 'present') return 'Di Ruangan';
    if (status === 'out_room' || status === 'absent') return 'Di Luar';
    return status;
  };

  const downloadExcel = async () => {
    try {
      const startIso = toIsoFromLocalInput(reportStart);
      const endIso = toIsoFromLocalInput(reportEnd);
      const response = await axios.get(`${API_BASE_URL}/report/excel`, {
        params: { start: startIso, end: endIso },
        responseType: 'blob',
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'report_monitoring.xlsx');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Error downloading report:', error);
      alert('Gagal download file Excel. Pastikan backend berjalan.');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900 font-sans">
      {/* Header */}
      <header className="bg-white shadow-sm border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="bg-blue-600 p-2 rounded-lg">
              <Camera className="text-white" size={24} />
            </div>
            <h1 className="text-xl font-bold tracking-tight">Monitoring Staf AI</h1>
          </div>
          <nav className="flex gap-4">
            <button 
              onClick={() => setActiveTab('dashboard')}
              className={`px-4 py-2 rounded-md transition-colors ${activeTab === 'dashboard' ? 'bg-blue-50 text-blue-600 font-medium' : 'text-gray-600 hover:bg-gray-100'}`}
            >
              Dashboard
            </button>
            <button 
              onClick={() => setActiveTab('employees')}
              className={`px-4 py-2 rounded-md transition-colors ${activeTab === 'employees' ? 'bg-blue-50 text-blue-600 font-medium' : 'text-gray-600 hover:bg-gray-100'}`}
            >
              Karyawan
            </button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        {activeTab === 'dashboard' ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Live Camera View */}
            <div className="lg:col-span-2 flex flex-col gap-4">
              <div className="bg-white p-4 rounded-xl shadow-sm border">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-semibold flex items-center gap-2">
                    <Camera className="text-blue-600" size={20} />
                    Kamera Langsung
                  </h2>
                  <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-green-100 text-green-700 text-xs font-medium">
                    <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                    Live
                  </span>
                </div>
                <div className="relative aspect-video bg-black rounded-lg overflow-hidden border">
                  <img 
                    src={`${API_BASE_URL}/video_feed`} 
                    alt="Video Stream" 
                    className="w-full h-full object-contain"
                    onError={(e) => {
                      e.target.style.display = 'none';
                      const container = e.target.parentElement;
                      if (!container.querySelector('.fallback-msg')) {
                        const msg = document.createElement('div');
                        msg.className = 'fallback-msg absolute inset-0 flex flex-col items-center justify-center text-gray-500 bg-gray-100';
                        msg.innerHTML = '<svg class="w-12 h-12 mb-2 opacity-20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path><circle cx="12" cy="13" r="4"></circle></svg><p>Koneksi Kamera Terputus</p>';
                        container.appendChild(msg);
                      }
                    }}
                  />
                </div>
              </div>

              {/* Recent Activity */}
              <div className="bg-white p-6 rounded-xl shadow-sm border">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-lg font-semibold flex items-center gap-2">
                    <ClipboardList className="text-blue-600" size={20} />
                    Aktivitas Terbaru
                  </h2>
                  <button onClick={fetchLogs} className="text-gray-400 hover:text-blue-600 transition-colors">
                    <RefreshCw size={18} />
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="text-left text-xs font-semibold text-gray-500 uppercase tracking-wider border-b">
                        <th className="pb-3">Nama Karyawan</th>
                        <th className="pb-3">Waktu</th>
                        <th className="pb-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {logs.length > 0 ? (
                        logs.map((log) => {
                          const employee = employees.find(e => e.id === log.employee_id);
                          return (
                            <tr key={log.id} className="text-sm">
                              <td className="py-4 font-medium">{employee ? employee.name : 'Unknown'}</td>
                              <td className="py-4 text-gray-600">
                                {format(new Date(log.timestamp), 'HH:mm:ss, dd MMM yyyy')}
                              </td>
                              <td className="py-4">
                                <span className="px-2.5 py-0.5 rounded-full bg-blue-100 text-blue-700 text-xs font-medium">
                                  {log.status === 'in_room' || log.status === 'present'
                                    ? 'Masuk Ruangan'
                                    : log.status === 'out_room' || log.status === 'absent'
                                      ? 'Keluar Ruangan'
                                      : log.status}
                                </span>
                              </td>
                            </tr>
                          );
                        })
                      ) : (
                        <tr>
                          <td colSpan="3" className="py-8 text-center text-gray-400 italic">
                            Belum ada aktivitas terdeteksi.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Sidebar: Register & Stats */}
            <div className="flex flex-col gap-8">
              {/* Stats Card */}
              <div className="bg-gradient-to-br from-blue-600 to-indigo-700 p-6 rounded-xl shadow-lg text-white">
                <h3 className="text-sm font-medium opacity-80 mb-1">Total Karyawan</h3>
                <div className="text-3xl font-bold mb-4">{employees.length}</div>
                <div className="h-1 w-full bg-white/20 rounded-full overflow-hidden">
                  <div className="h-full bg-white w-1/3"></div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-xl shadow-sm border">
                <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
                  Status Real-time
                </h2>
                <div className="flex flex-col gap-2">
                  {statuses.length > 0 ? (
                    statuses.map((s) => (
                      <div key={s.employee_id} className="flex items-center justify-between text-sm">
                        <div className="font-medium">{s.name}</div>
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                            (s.status === 'in_room' || s.status === 'present')
                              ? 'bg-green-100 text-green-700'
                              : 'bg-gray-100 text-gray-700'
                          }`}
                        >
                          {getStatusLabel(s.status)}
                        </span>
                      </div>
                    ))
                  ) : (
                    <div className="text-sm text-gray-500">Belum ada status.</div>
                  )}
                </div>
              </div>

              <div className="bg-white p-6 rounded-xl shadow-sm border">
                <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
                  Export Excel
                </h2>
                <div className="grid grid-cols-1 gap-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Mulai</label>
                    <input
                      type="datetime-local"
                      value={reportStart}
                      onChange={(e) => setReportStart(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Sampai</label>
                    <input
                      type="datetime-local"
                      value={reportEnd}
                      onChange={(e) => setReportEnd(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={downloadExcel}
                    className="mt-1 w-full py-2 px-4 rounded-lg bg-gray-900 text-white font-semibold hover:bg-black transition-colors shadow-sm flex items-center justify-center gap-2"
                  >
                    <Download size={18} />
                    Download Excel
                  </button>
                </div>
              </div>

              {/* Registration Form */}
              <div className="bg-white p-6 rounded-xl shadow-sm border">
                <h2 className="text-lg font-semibold flex items-center gap-2 mb-6">
                  <UserPlus className="text-blue-600" size={20} />
                  Daftar Karyawan Baru
                </h2>
                <form onSubmit={handleRegister} className="flex flex-col gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Nama Lengkap</label>
                    <input 
                      type="text" 
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Masukkan nama..."
                      className="w-full px-4 py-2 rounded-lg border focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all"
                      required
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Foto Wajah</label>
                    <input 
                      type="file" 
                      onChange={(e) => setFile(e.target.files[0])}
                      className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 cursor-pointer"
                      required
                      accept="image/*"
                    />
                  </div>
                  <button 
                    type="submit" 
                    disabled={loading}
                    className={`mt-2 w-full py-2 px-4 rounded-lg bg-blue-600 text-white font-semibold hover:bg-blue-700 transition-colors shadow-sm ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}
                  >
                    {loading ? 'Mendaftarkan...' : 'Simpan Karyawan'}
                  </button>
                </form>
              </div>
            </div>
          </div>
        ) : (
          /* Employees Tab */
          <div className="bg-white p-8 rounded-xl shadow-sm border">
            <div className="flex items-center justify-between mb-8">
              <h2 className="text-2xl font-bold flex items-center gap-2">
                <Users className="text-blue-600" size={28} />
                Daftar Karyawan
              </h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {employees.length > 0 ? (
                employees.map((emp) => (
                  <div key={emp.id} className="group relative bg-gray-50 rounded-xl overflow-hidden border hover:border-blue-300 hover:shadow-md transition-all">
                    <div className="aspect-square bg-gray-200">
                      <img 
                        src={`${API_BASE_URL}/known_faces/${emp.image_path.split('/').pop()}`} 
                        alt={emp.name}
                        className="w-full h-full object-cover"
                        onError={(e) => {
                          e.target.src = 'https://ui-avatars.com/api/?name=' + encodeURIComponent(emp.name) + '&background=random&size=256';
                        }}
                      />
                    </div>
                    <div className="p-4">
                      <h3 className="font-bold text-lg">{emp.name}</h3>
                      <p className="text-sm text-gray-500">ID Karyawan: #{emp.id}</p>
                    </div>
                  </div>
                ))
              ) : (
                <div className="col-span-full py-12 text-center text-gray-400">
                  Belum ada karyawan yang terdaftar.
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
