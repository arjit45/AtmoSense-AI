import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { Eye, EyeOff, CloudRain, Loader2 } from 'lucide-react';

export default function Login() {
  const navigate = useNavigate();
  const { login, register } = useAuthStore();
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isRegister) {
        await register(username, email, password);
      } else {
        await login(username, password);
      }
      navigate('/network', { replace: true });
    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'Authentication failed';
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#f6f3f1] font-mono px-4">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-3">
            <div className="w-5 h-5 rounded-full bg-[#3b82f6]" />
            <h1 className="font-serif text-3xl tracking-tight text-[#4b5563] font-normal">AtmoSense AI</h1>
            <CloudRain className="w-5 h-5 text-[#3b82f6]" />
          </div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#797776]">QC Intelligence Dashboard</p>
        </div>

        <div className="bg-white border border-[#cecac8] rounded-3xl p-8 shadow-sm space-y-6">
          <div>
            <h2 className="font-serif text-xl text-[#4b5563] font-normal">{isRegister ? 'Create Account' : 'Sign In'}</h2>
            <p className="text-[11px] text-[#797776] mt-1">{isRegister ? 'Register a new viewer account' : 'Enter your credentials to access the dashboard'}</p>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-[#797776] font-semibold">Username</label>
              <input type="text" value={username} onChange={(e) => setUsername(e.target.value)} required autoComplete="username" placeholder="Enter username" className="w-full bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2.5 text-sm text-[#4b5563] placeholder-[#bbb] focus:outline-none focus:border-[#3b82f6] transition-colors" />
            </div>
            {isRegister && (
              <div className="space-y-1.5">
                <label className="text-[10px] uppercase tracking-wider text-[#797776] font-semibold">Email</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" placeholder="user@atmosense.ai" className="w-full bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2.5 text-sm text-[#4b5563] placeholder-[#bbb] focus:outline-none focus:border-[#3b82f6] transition-colors" />
              </div>
            )}
            <div className="space-y-1.5">
              <label className="text-[10px] uppercase tracking-wider text-[#797776] font-semibold">Password</label>
              <div className="relative">
                <input type={showPassword ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete={isRegister ? 'new-password' : 'current-password'} placeholder={isRegister ? 'Minimum 6 characters' : 'Enter password'} className="w-full bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2.5 pr-10 text-sm text-[#4b5563] placeholder-[#bbb] focus:outline-none focus:border-[#3b82f6] transition-colors" />
                <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#797776] hover:text-[#4b5563]">{showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}</button>
              </div>
            </div>
            {error && (<div className="bg-[#fee2e2] border border-[#fca5a5] rounded-2xl px-4 py-2.5 text-[11px] text-[#991b1b]">{error}</div>)}
            <button type="submit" disabled={loading || !username || !password} className="w-full bg-[#3b82f6] text-white rounded-full py-2.5 text-xs uppercase tracking-wider font-semibold hover:bg-[#2563eb] disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2">
              {loading ? (<><Loader2 className="w-3.5 h-3.5 animate-spin" /> {isRegister ? 'Creating...' : 'Signing In...'}</>) : (isRegister ? 'Create Account' : 'Sign In')}
            </button>
          </form>
          <div className="text-center">
            <button onClick={() => { setIsRegister(!isRegister); setError(''); }} className="text-[11px] text-[#3b82f6] hover:underline">{isRegister ? 'Already have an account? Sign in' : "Don't have an account? Register"}</button>
          </div>

        </div>
        <p className="text-center text-[10px] text-[#797776] tracking-wider uppercase">AtmoSense AI &mdash; Intelligent Weather Station QC</p>
      </div>
    </div>
  );
}
