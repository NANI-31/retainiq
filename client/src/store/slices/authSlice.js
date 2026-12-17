import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import {
  apiClient,
  extractApiError,
  readStoredSession,
  setAuthToken,
  writeStoredSession,
} from '@/lib/apiClient'

const stored = readStoredSession()
if (stored?.tokens?.access_token) {
  setAuthToken(stored.tokens.access_token)
}

export const registerOrganization = createAsyncThunk(
  'auth/register',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/auth/register', payload)
      writeStoredSession(res.data)
      setAuthToken(res.data.tokens.access_token)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Registration failed.'))
    }
  },
)

export const loginUser = createAsyncThunk(
  'auth/login',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/auth/login', payload)
      writeStoredSession(res.data)
      setAuthToken(res.data.tokens.access_token)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Invalid credentials.'))
    }
  },
)

export const fetchCurrentSession = createAsyncThunk(
  'auth/me',
  async (_, { rejectWithValue }) => {
    try {
      const res = await apiClient.get('/auth/me')
      const prev = readStoredSession()
      if (prev) {
        writeStoredSession({ ...prev, user: res.data.user, organization: res.data.organization })
      }
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Session check failed.'))
    }
  },
)

export const logoutUser = createAsyncThunk('auth/logout', async () => {
  try {
    await apiClient.post('/auth/logout')
  } catch {
    // Clear local session regardless of network response
  }
  writeStoredSession(null)
  setAuthToken(null)
})

const authSlice = createSlice({
  name: 'auth',
  initialState: {
    user: stored?.user || null,
    organization: stored?.organization || null,
    accessToken: stored?.tokens?.access_token || null,
    loading: false,
    error: null,
  },
  reducers: {
    clearAuthError(state) {
      state.error = null
    },
    forceLogout(state) {
      state.user = null
      state.organization = null
      state.accessToken = null
      writeStoredSession(null)
      setAuthToken(null)
    },
    updateOrgThresholdLocal(state, action) {
      if (state.organization) {
        state.organization.decision_threshold = action.payload
      }
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(registerOrganization.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(registerOrganization.fulfilled, (state, action) => {
        state.loading = false
        state.user = action.payload.user
        state.organization = action.payload.organization
        state.accessToken = action.payload.tokens.access_token
      })
      .addCase(registerOrganization.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(loginUser.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.loading = false
        state.user = action.payload.user
        state.organization = action.payload.organization
        state.accessToken = action.payload.tokens.access_token
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(fetchCurrentSession.fulfilled, (state, action) => {
        state.user = action.payload.user
        state.organization = action.payload.organization
      })
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null
        state.organization = null
        state.accessToken = null
      })
  },
})

export const { clearAuthError, forceLogout, updateOrgThresholdLocal } = authSlice.actions
export default authSlice.reducer
