import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient, extractApiError } from '@/lib/apiClient'

export const fetchCustomers = createAsyncThunk(
  'customers/list',
  async (params = {}, { rejectWithValue }) => {
    try {
      const res = await apiClient.get('/customers', { params })
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load customers.'))
    }
  },
)

export const fetchCustomerDetail = createAsyncThunk(
  'customers/detail',
  async (customerId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/customers/${customerId}`)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to load customer detail.'))
    }
  },
)

export const createCustomer = createAsyncThunk(
  'customers/create',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/customers', payload)
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'Failed to score customer.'))
    }
  },
)

export const uploadCustomersCsv = createAsyncThunk(
  'customers/uploadCsv',
  async (file, { rejectWithValue }) => {
    try {
      const formData = new FormData()
      formData.append('file', file)
      const res = await apiClient.post('/customers/upload-csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data
    } catch (err) {
      return rejectWithValue(extractApiError(err, 'CSV upload failed.'))
    }
  },
)

const customersSlice = createSlice({
  name: 'customers',
  initialState: {
    items: [],
    total: 0,
    page: 1,
    pageSize: 25,
    currentDetail: null,
    activeJob: null,
    loading: false,
    detailLoading: false,
    error: null,
  },
  reducers: {
    clearCustomerDetail(state) {
      state.currentDetail = null
    },
    setActiveJob(state, action) {
      state.activeJob = action.payload
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchCustomers.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchCustomers.fulfilled, (state, action) => {
        state.loading = false
        state.items = action.payload.items
        state.total = action.payload.total
        state.page = action.payload.page
        state.pageSize = action.payload.page_size
      })
      .addCase(fetchCustomers.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(fetchCustomerDetail.pending, (state) => {
        state.detailLoading = true
        state.error = null
      })
      .addCase(fetchCustomerDetail.fulfilled, (state, action) => {
        state.detailLoading = false
        state.currentDetail = action.payload
      })
      .addCase(fetchCustomerDetail.rejected, (state, action) => {
        state.detailLoading = false
        state.error = action.payload
      })
      .addCase(createCustomer.fulfilled, (state, action) => {
        state.currentDetail = action.payload
      })
      .addCase(uploadCustomersCsv.fulfilled, (state, action) => {
        state.activeJob = {
          id: action.payload.job_id,
          status: action.payload.status,
          progress: 0,
          total_rows: action.payload.rows_ingested,
          processed_rows: 0,
        }
      })
  },
})

export const { clearCustomerDetail, setActiveJob } = customersSlice.actions
export default customersSlice.reducer
