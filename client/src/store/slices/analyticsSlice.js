import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient, extractApiError } from '@/lib/apiClient'

export const fetchOverviewAnalytics = createAsyncThunk(
  'analytics/overview',
  async (_, { rejectWithValue }) => {
    try {
      const res = await apiClient.get('/analytics/overview')
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load KPI overview.'))
    }
  },
)

export const fetchCohortsAndSegments = createAsyncThunk(
  'analytics/cohortsSegments',
  async (_, { rejectWithValue }) => {
    try {
      const [cohortsRes, segmentsRes] = await Promise.all([
        apiClient.get('/analytics/cohorts'),
        apiClient.get('/analytics/segments'),
      ])
      return { cohorts: cohortsRes.data, segments: segmentsRes.data }
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load cohorts and segments.'))
    }
  },
)

export const fetchModelsAndDrift = createAsyncThunk(
  'analytics/modelsDrift',
  async (_, { rejectWithValue }) => {
    try {
      const [modelsRes, driftRes] = await Promise.all([
        apiClient.get('/models'),
        apiClient.get('/analytics/drift'),
      ])
      return { models: modelsRes.data, drift: driftRes.data }
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load models workbench.'))
    }
  },
)

export const simulateThresholdCurve = createAsyncThunk(
  'analytics/simulateThreshold',
  async (costConfig, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/models/threshold-simulate', costConfig)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Threshold simulation failed.'))
    }
  },
)

export const activateThreshold = createAsyncThunk(
  'analytics/activateThreshold',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.patch('/models/threshold', payload)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to activate threshold.'))
    }
  },
)

const analyticsSlice = createSlice({
  name: 'analytics',
  initialState: {
    overview: null,
    cohorts: [],
    segments: [],
    modelsData: null,
    simulatedEconomics: null,
    driftReport: null,
    loading: false,
    simulating: false,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchOverviewAnalytics.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchOverviewAnalytics.fulfilled, (state, action) => {
        state.loading = false
        state.overview = action.payload
      })
      .addCase(fetchOverviewAnalytics.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(fetchCohortsAndSegments.fulfilled, (state, action) => {
        state.cohorts = action.payload.cohorts
        state.segments = action.payload.segments
      })
      .addCase(fetchModelsAndDrift.fulfilled, (state, action) => {
        state.modelsData = action.payload.models
        state.driftReport = action.payload.drift
      })
      .addCase(simulateThresholdCurve.pending, (state) => {
        state.simulating = true
      })
      .addCase(simulateThresholdCurve.fulfilled, (state, action) => {
        state.simulating = false
        state.simulatedEconomics = action.payload
      })
      .addCase(simulateThresholdCurve.rejected, (state) => {
        state.simulating = false
      })
  },
})

export default analyticsSlice.reducer
