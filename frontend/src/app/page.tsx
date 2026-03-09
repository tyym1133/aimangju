export default function Home() {
  return (
    <div className="text-center py-20">
      <h1 className="text-4xl font-bold text-gray-900 mb-4">Manju</h1>
      <p className="text-lg text-gray-600 mb-8">AI漫剧自动化生产系统</p>
      <div className="flex justify-center gap-4">
        <a
          href="/dashboard"
          className="px-6 py-3 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700"
        >
          进入仪表盘
        </a>
      </div>
    </div>
  );
}
