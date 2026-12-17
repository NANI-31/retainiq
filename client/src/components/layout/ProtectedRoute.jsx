import { useSelector } from 'react-redux'
import { Navigate, Outlet } from 'react-router'
import { AppShell } from '@/components/layout/AppShell'

export function ProtectedRoute({ allowedRoles }) {
  const { accessToken, user } = useSelector((state) => state.auth)

  if (!accessToken) {
    return <Navigate to="/login" replace />
  }

  if (allowedRoles?.length && user?.role && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <AppShell>
      <Outlet />
    </AppShell>
  )
}
