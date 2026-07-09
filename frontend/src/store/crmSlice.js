import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'

// --- Async Thunks ---

export const fetchHcps = createAsyncThunk(
  'crm/fetchHcps',
  async (_, { rejectWithValue }) => {
    try {
      const response = await fetch('/api/hcps')
      if (!response.ok) throw new Error('Failed to fetch HCPs')
      return await response.json()
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const fetchProducts = createAsyncThunk(
  'crm/fetchProducts',
  async (_, { rejectWithValue }) => {
    try {
      const response = await fetch('/api/products')
      if (!response.ok) throw new Error('Failed to fetch products')
      return await response.json()
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const fetchInteractions = createAsyncThunk(
  'crm/fetchInteractions',
  async (hcpId, { rejectWithValue }) => {
    try {
      const response = await fetch(`/api/interactions?hcp_id=${hcpId}`)
      if (!response.ok) throw new Error('Failed to fetch interactions')
      return await response.json()
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const fetchFollowups = createAsyncThunk(
  'crm/fetchFollowups',
  async (hcpId, { rejectWithValue }) => {
    try {
      const response = await fetch(`/api/followups?hcp_id=${hcpId}`)
      if (!response.ok) throw new Error('Failed to fetch follow-ups')
      return await response.json()
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const submitInteraction = createAsyncThunk(
  'crm/submitInteraction',
  async ({ id, data }, { rejectWithValue, dispatch }) => {
    try {
      const url = id ? `/api/interactions/${id}` : '/api/interactions'
      const method = id ? 'PUT' : 'POST'
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Failed to submit interaction')
      }
      
      const result = await response.json()
      
      // Refresh interactions and followups
      dispatch(fetchInteractions(data.hcp_id))
      dispatch(fetchFollowups(data.hcp_id))
      
      return result;
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const toggleFollowup = createAsyncThunk(
  'crm/toggleFollowup',
  async ({ id, nextStatus, hcpId }, { rejectWithValue, dispatch }) => {
    try {
      const response = await fetch(`/api/followups/${id}?status_update=${nextStatus}`, {
        method: 'PUT'
      })
      if (!response.ok) throw new Error('Failed to update follow-up')
      const result = await response.json()
      
      // Refresh followups
      dispatch(fetchFollowups(hcpId))
      
      return result
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

export const sendChatMessage = createAsyncThunk(
  'crm/sendChatMessage',
  async ({ message, hcpId, history }, { rejectWithValue, dispatch }) => {
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          hcp_id: hcpId,
          history
        })
      })
      if (!response.ok) throw new Error('Agent service error')
      const data = await response.json()
      
      // If the agent updated the form or logged an interaction, trigger a refresh of timelines
      if (data.updated_form && hcpId) {
        dispatch(fetchInteractions(hcpId))
        dispatch(fetchFollowups(hcpId))
      }
      
      return data
    } catch (err) {
      return rejectWithValue(err.message)
    }
  }
)

// --- Slice Definition ---

const initialState = {
  hcps: [],
  products: [],
  selectedHcpId: null,
  interactions: [],
  followups: [],
  chats: [],
  activeForm: {
    hcp_id: null,
    interaction_type: 'In-person',
    summary: '',
    products_discussed: '', // Stored as comma-separated in DB/Form
    follow_up_required: false,
    follow_up_date: '',
    follow_up_notes: '',
    status: 'logged'
  },
  editingInteractionId: null, // If set, we are editing this existing interaction
  loading: false,
  chatLoading: false,
  error: null,
  successMessage: null
}

const crmSlice = createSlice({
  name: 'crm',
  initialState,
  reducers: {
    selectHcp: (state, action) => {
      state.selectedHcpId = action.payload
      state.activeForm.hcp_id = action.payload
      state.chats = [
        {
          sender: 'agent',
          text: `Hello! I am your AI CRM Assistant. I am ready to help you log or edit interactions. Feel free to use the form or chat with me here.`,
          timestamp: new Date().toISOString()
        }
      ]
      state.editingInteractionId = null
      // Clear form except hcp_id
      state.activeForm = {
        hcp_id: action.payload,
        interaction_type: 'In-person',
        summary: '',
        products_discussed: '',
        follow_up_required: false,
        follow_up_date: '',
        follow_up_notes: '',
        status: 'logged'
      }
    },
    updateFormField: (state, action) => {
      const { field, value } = action.payload
      state.activeForm[field] = value
    },
    setEditingInteraction: (state, action) => {
      const interaction = action.payload
      state.editingInteractionId = interaction.id
      state.activeForm = {
        hcp_id: interaction.hcp_id,
        interaction_type: interaction.interaction_type,
        summary: interaction.summary,
        products_discussed: interaction.products_discussed || '',
        follow_up_required: interaction.follow_up_required,
        follow_up_date: interaction.follow_up_date || '',
        follow_up_notes: interaction.follow_up_notes || '',
        status: interaction.status
      }
    },
    clearEditing: (state) => {
      state.editingInteractionId = null
      state.activeForm = {
        hcp_id: state.selectedHcpId,
        interaction_type: 'In-person',
        summary: '',
        products_discussed: '',
        follow_up_required: false,
        follow_up_date: '',
        follow_up_notes: '',
        status: 'logged'
      }
    },
    addUserMessage: (state, action) => {
      state.chats.push({
        sender: 'user',
        text: action.payload,
        timestamp: new Date().toISOString()
      })
    },
    clearStatus: (state) => {
      state.error = null
      state.successMessage = null
    }
  },
  extraReducers: (builder) => {
    builder
      // Fetch HCPs
      .addCase(fetchHcps.pending, (state) => { state.loading = true })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.loading = false
        state.hcps = action.payload
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      // Fetch Products
      .addCase(fetchProducts.fulfilled, (state, action) => {
        state.products = action.payload
      })
      // Fetch Interactions
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.interactions = action.payload
      })
      // Fetch Followups
      .addCase(fetchFollowups.fulfilled, (state, action) => {
        state.followups = action.payload
      })
      // Submit Interaction
      .addCase(submitInteraction.pending, (state) => { state.loading = true })
      .addCase(submitInteraction.fulfilled, (state) => {
        state.loading = false
        state.successMessage = state.editingInteractionId ? "Interaction updated successfully!" : "Interaction logged successfully!"
        state.editingInteractionId = null
        // Clear active form
        state.activeForm = {
          hcp_id: state.selectedHcpId,
          interaction_type: 'In-person',
          summary: '',
          products_discussed: '',
          follow_up_required: false,
          follow_up_date: '',
          follow_up_notes: '',
          status: 'logged'
        }
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      // Send Chat Message
      .addCase(sendChatMessage.pending, (state) => {
        state.chatLoading = true
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatLoading = false
        const { reply, extracted_data } = action.payload
        
        // Add Agent Reply to chat
        state.chats.push({
          sender: 'agent',
          text: reply,
          timestamp: new Date().toISOString()
        })
        
        // Sync the form fields if the Agent extracted entities
        if (extracted_data) {
          if (extracted_data.interaction_type) {
            state.activeForm.interaction_type = extracted_data.interaction_type
          }
          if (extracted_data.summary) {
            state.activeForm.summary = extracted_data.summary
          }
          if (extracted_data.products_discussed) {
            state.activeForm.products_discussed = Array.isArray(extracted_data.products_discussed)
              ? extracted_data.products_discussed.join(', ')
              : extracted_data.products_discussed
          }
          if (extracted_data.follow_up_required !== undefined) {
            state.activeForm.follow_up_required = extracted_data.follow_up_required
          }
          if (extracted_data.follow_up_date) {
            state.activeForm.follow_up_date = extracted_data.follow_up_date
          }
          if (extracted_data.follow_up_notes) {
            state.activeForm.follow_up_notes = extracted_data.follow_up_notes
          }
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.chatLoading = false
        state.chats.push({
          sender: 'agent',
          text: `Sorry, I encountered an error while processing your request: ${action.payload}. Please try again.`,
          timestamp: new Date().toISOString()
        })
      })
  }
})

export const { selectHcp, updateFormField, setEditingInteraction, clearEditing, addUserMessage, clearStatus } = crmSlice.actions
export default crmSlice.reducer
