import { Loader2 } from 'lucide-react'
import { lazy, Suspense, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Navigate, Route, Routes } from 'react-router'
import { ProtectedRoute } from '@/components/layout/ProtectedRoute'
import { registerUnauthorizedHandler } from '@/lib/apiClient'
import { fetchCurrentSession, forceLogout } from '@/store/slices/authSlice'

const LoginPage = lazy(() => import('@/pages/LoginPage'))
const RegisterOrgPage = lazy(() => import('@/pages/RegisterOrgPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const CustomersPage = lazy(() => import('@/pages/CustomersPage'))
const CustomerDetailPage = lazy(() => import('@/pages/CustomerDetailPage'))
const CohortsSegmentsPage = lazy(() => import('@/pages/CohortsSegmentsPage'))
const ModelsWorkbenchPage = lazy(() => import('@/pages/ModelsWorkbenchPage'))
const CampaignsPage = lazy(() => import('@/pages/CampaignsPage'))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage'))

function PageLoader() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center text-ink-muted">
      <Loader2 className="h-6 w-6 animate-spin text-accent" />
    </div>
  )
}

export default function App() {
  const dispatch = useDispatch()
  const { accessToken } = useSelector((state) => state.auth)

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      dispatch(forceLogout())
    })
  }, [dispatch])

  useEffect(() => {
    if (accessToken) {
      dispatch(fetchCurrentSession())
    }
  }, [accessToken, dispatch])

  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterOrgPage />} />

        <Route element={<ProtectedRoute />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/customers" element={<CustomersPage />} />
          <Route path="/customers/:customerId" element={<CustomerDetailPage />} />
          <Route path="/cohorts" element={<CohortsSegmentsPage />} />
          <Route path="/models" element={<ModelsWorkbenchPage />} />
          <Route path="/campaigns" element={<CampaignsPage />} />
        </Route>

        <Route
          path="/"
          element={<Navigate to={accessToken ? '/dashboard' : '/login'} replace />}
        />
        <Route
          path="*"
          element={accessToken ? <NotFoundPage /> : <Navigate to="/login" replace />}
        />
      </Routes>
    </Suspense>
  )
}
