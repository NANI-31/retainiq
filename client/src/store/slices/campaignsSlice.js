import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient, extractApiError } from '@/lib/apiClient'

export const fetchCampaigns = createAsyncThunk(
  'campaigns/list',
  async (_, { rejectWithValue }) => {
    try {
      const res = await apiClient.get('/campaigns')
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load retention campaigns.'))
    }
  },
)

export const createCampaign = createAsyncThunk(
  'campaigns/create',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/campaigns', payload)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to create campaign.'))
    }
  },
)

export const updateCampaign = createAsyncThunk(
  'campaigns/update',
  async ({ campaignId, updates }, { rejectWithValue }) => {
    try {
      const res = await apiClient.patch(`/campaigns/${campaignId}`, updates)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to update campaign.'))
    }
  },
)

const campaignsSlice = createSlice({
  name: 'campaigns',
  initialState: {
    items: [],
    loading: false,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchCampaigns.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchCampaigns.fulfilled, (state, action) => {
        state.loading = false
        state.items = action.payload
      })
      .addCase(fetchCampaigns.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(createCampaign.fulfilled, (state, action) => {
        state.items.unshift(action.payload)
      })
      .addCase(updateCampaign.fulfilled, (state, action) => {
        const idx = state.items.findIndex((c) => c.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
      })
  },
})

export default campaignsSlice.reducer
