import { configureStore } from '@reduxjs/toolkit'
import crmReducer from './crmSlice'

const store = configureStore({
  reducer: {
    crm: crmReducer
  }
})

export default store
