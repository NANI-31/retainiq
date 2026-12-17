import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient, extractApiError } from '@/lib/apiClient'

export const runWhatIfSimulation = createAsyncThunk(
  'predictions/whatIf',
  async ({ customerId, overrides }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/predictions/what-if', {
        customer_id: customerId,
        overrides,
      })
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'What-If simulation failed.'))
    }
  },
)

export const triggerBatchRescore = createAsyncThunk(
  'predictions/batchRescore',
  async (_, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/predictions/batch')
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to start batch scoring.'))
    }
  },
)

const predictionsSlice = createSlice({
  name: 'predictions',
  initialState: {
    whatIfResult: null,
    whatIfLoading: false,
    error: null,
  },
  reducers: {
    clearWhatIf(state) {
      state.whatIfResult = null
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(runWhatIfSimulation.pending, (state) => {
        state.whatIfLoading = true
        state.error = null
      })
      .addCase(runWhatIfSimulation.fulfilled, (state, action) => {
        state.whatIfLoading = false
        state.whatIfResult = action.payload
      })
      .addCase(runWhatIfSimulation.rejected, (state, action) => {
        state.whatIfLoading = false
        state.error = action.payload
      })
  },
})

export const { clearWhatIf } = predictionsSlice.actions
export default predictionsSlice.reducer
