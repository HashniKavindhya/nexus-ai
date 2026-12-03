
import { Outlet } from 'react-router-dom';

import Sidebar from '../components/Sidebar';
import Header from '../components/Header';

export default function AppLayout() {

  return (
    <div className="flex min-h-screen
      bg-[#090e1a] text-slate-200">

      <Sidebar />

      <div className="flex flex-1
        min-w-0 flex-col">

        <Header />

        <main className="flex-1 p-4 md:p-8">

          <Outlet />

        </main>

      </div>

    </div>
  );
}
