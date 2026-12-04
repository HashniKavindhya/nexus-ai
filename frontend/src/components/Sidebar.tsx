
import { NavLink } from 'react-router-dom';

import {
  BrainCircuit,
  LayoutDashboard,
  Files,
  Settings,
  ChartNoAxesCombined,
} from 'lucide-react';

const navigation = [
  {
    name: 'Workspace',
    path: '/',
    icon: LayoutDashboard,
  },
  {
    name: 'Documents',
    path: '/documents',
    icon: Files,
  },
  {
    name: 'Analytics',
    path: '/analytics',
    icon: ChartNoAxesCombined,
  },
  {
    name: 'Settings',
    path: '/settings',
    icon: Settings,
  },
];

export default function Sidebar() {
  return (
    <aside className="w-64 min-h-screen
      border-r border-slate-800
      bg-[#0d1424] p-5 hidden md:flex
      flex-col">

      <div className="flex items-center
        gap-3 mb-10">

        <div className="bg-indigo-600
          p-2.5 rounded-xl">

          <BrainCircuit size={25} />

        </div>

        <div>
          <h1 className="text-xl font-bold">
            NexusAI
          </h1>

          <p className="text-xs text-slate-500">
            Research Intelligence
          </p>
        </div>

      </div>

      <p className="text-xs uppercase
        tracking-widest text-slate-500 mb-4">
        Navigation
      </p>

      <nav className="space-y-2">

        {navigation.map((item) => {

          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3
                 rounded-lg px-4 py-3
                 text-sm transition-colors
                 ${
                   isActive
                     ? 'bg-indigo-500/15 text-indigo-300'
                     : 'text-slate-400 hover:bg-slate-800'
                 }`
              }
            >
              <Icon size={19} />
              {item.name}
            </NavLink>
          );
        })}

      </nav>

      <div className="mt-auto border-t
        border-slate-800 pt-5">

        <p className="text-xs text-slate-500">
          NexusAI · Local development
        </p>

        <p className="text-xs text-indigo-400 mt-2">
          Multi-Agent Research Platform
        </p>

      </div>

    </aside>
  );
}
