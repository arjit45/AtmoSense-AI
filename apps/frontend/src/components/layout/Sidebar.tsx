import { NavLink } from 'react-router-dom';



import { 



  LayoutDashboard, 



  MapPin, 



  AlertTriangle, 



  FileText, 



  Activity, 



  Zap, 



  Cpu, 



  BarChart3



} from 'lucide-react';







const navItems = [



  { path: '/network', label: 'Network Health', icon: LayoutDashboard },



  { path: '/weather', label: 'Live Weather Map', icon: MapPin },



  { path: '/anomalies', label: 'Anomaly Stream', icon: AlertTriangle },



  { path: '/evidence', label: 'Evidence (XAI)', icon: FileText },



  { path: '/healing', label: 'Self-Healing Audit', icon: Activity },



  { path: '/health', label: 'Sensor Health', icon: Cpu },



  { path: '/energy', label: 'Energy & Edge', icon: Zap },



  { path: '/benchmarks', label: 'Benchmarks', icon: BarChart3 },



];







export default function Sidebar() {



  return (



    <aside className="w-64 bg-[#faf7f2] dark:bg-[#ebe6de] border-r border-[#cecac8] flex flex-col h-screen shrink-0 font-mono">



      {/* Brand Header */}



      <div className="p-6 border-b border-[#cecac8] flex items-center gap-3">



        <div className="w-4 h-4 rounded-full bg-[#3b82f6]" />



        <div>



          <h1 className="font-serif text-xl tracking-tight text-[#4b5563] font-normal leading-none">



            AtmoSense AI



          </h1>



          <span className="text-[11px] uppercase tracking-wider text-[#797776] font-mono">



            QC Intelligence v1.9



          </span>



        </div>



      </div>







      {/* Navigation Links */}



      <nav className="flex-1 p-4 space-y-1.5 overflow-y-auto">



        {navItems.map((item) => {



          const Icon = item.icon;



          return (



            <NavLink



              key={item.path}



              to={item.path}



              className={({ isActive }) =>



                `flex items-center gap-3 px-4 py-3 rounded-full text-xs uppercase tracking-wider font-mono transition-all ${



                  isActive



                    ? 'bg-[#3b82f6] text-white shadow-sm'



                    : 'text-[#4e4d4d] hover:bg-[#cfdaf5]/50 hover:text-[#4b5563]'



                }`



              }



            >



              <Icon className="w-4 h-4 shrink-0" />



              <span>{item.label}</span>



            </NavLink>



          );



        })}



      </nav>







      {/* Footer Metadata */}



      <div className="p-4 m-4 rounded-2xl bg-[#cfdaf5]/40 border border-[#cecac8] text-[11px] text-[#4e4d4d] space-y-1 font-mono">



        <div className="flex items-center justify-between font-semibold text-[#4b5563]">



          <span>SIH Baseline</span>



          <span className="w-2 h-2 rounded-full bg-[#3b82f6]" />



        </div>



        <p className="text-[10px] text-[#797776] leading-tight mt-0.5">



          100% Extreme Weather Preserved • 0.00 FA/1k



        </p>



      </div>



    </aside>



  );



}



