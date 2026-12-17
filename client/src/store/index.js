import { configureStore } from '@reduxjs/toolkit'
import analyticsReducer from '@/store/slices/analyticsSlice'
import authReducer from '@/store/slices/authSlice'
import campaignsReducer from '@/store/slices/campaignsSlice'
import customersReducer from '@/store/slices/customersSlice'
import predictionsReducer from '@/store/slices/predictionsSlice'

export const store = configureStore({
  reducer: {
    auth: authReducer,
    customers: customersReducer,
    predictions: predictionsReducer,
    analytics: analyticsReducer,
    campaigns: campaignsReducer,
  },
})
