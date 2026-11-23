import { Sidebar } from "@/components/Sidebar";

export default function AppLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <div className="min-h-full flex w-full">
      <Sidebar />
      <main className="flex-1 flex flex-col min-h-screen md:ml-64 bg-[#000000]">
        {children}
      </main>
    </div>
  );
}
