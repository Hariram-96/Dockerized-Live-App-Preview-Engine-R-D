import { Rocket } from 'lucide-react'

export default function App() {
  return (
    <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-slate-900 to-slate-800">
      <div className="text-center space-y-6 p-8">
        <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-blue-500/10 backdrop-blur-sm border border-blue-500/20">
          <Rocket className="w-10 h-10 text-blue-400" />
        </div>
        <div className="space-y-2">
          <h1 className="text-4xl font-bold text-white">
            Preview Ready
          </h1>
          <p className="text-slate-400 text-lg">
            Push code to see live changes with HMR
          </p>
        </div>
        <div className="flex items-center justify-center gap-2 text-sm text-slate-500">
          <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
          <span>All packages pre-installed</span>
        </div>
      </div>
    </div>
  )
}
