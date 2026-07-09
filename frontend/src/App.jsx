import React, { useEffect, useState, useRef } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import {
  MessageSquare,
  ClipboardList,
  History,
  Calendar,
  BookOpen,
  Search,
  Send,
  AlertCircle,
  CheckCircle,
  FileEdit,
  UserPlus,
  RefreshCw,
  PlusCircle,
  User,
  ExternalLink,
  ChevronRight
} from 'lucide-react'

import {
  fetchHcps,
  fetchProducts,
  fetchInteractions,
  fetchFollowups,
  selectHcp,
  updateFormField,
  setEditingInteraction,
  clearEditing,
  addUserMessage,
  sendChatMessage,
  submitInteraction,
  toggleFollowup,
  clearStatus
} from './store/crmSlice'

export default function App() {
  const dispatch = useDispatch()
  
  // Redux Selectors
  const {
    hcps,
    products,
    selectedHcpId,
    interactions,
    followups,
    chats,
    activeForm,
    editingInteractionId,
    loading,
    chatLoading,
    error,
    successMessage
  } = useSelector((state) => state.crm)

  // Local Component State
  const [searchQuery, setSearchQuery] = useState('')
  const [showDropdown, setShowDropdown] = useState(false)
  const [chatInput, setChatInput] = useState('')
  const [activeTab, setActiveTab] = useState('form') // form, timeline, followups, reference
  
  const chatEndRef = useRef(null)
  
  // Initial API loads
  useEffect(() => {
    dispatch(fetchHcps())
    dispatch(fetchProducts())
  }, [dispatch])

  // Automatically select the first HCP if none is selected, to make the interface rich immediately
  useEffect(() => {
    if (hcps.length > 0 && !selectedHcpId) {
      dispatch(selectHcp(hcps[0].id))
      dispatch(fetchInteractions(hcps[0].id))
      dispatch(fetchFollowups(hcps[0].id))
    }
  }, [hcps, selectedHcpId, dispatch])

  // Scroll chat to bottom on new message
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chats, chatLoading])

  // Clear toast notifications after 4 seconds
  useEffect(() => {
    if (error || successMessage) {
      const timer = setTimeout(() => {
        dispatch(clearStatus())
      }, 4000)
      return () => clearTimeout(timer)
    }
  }, [error, successMessage, dispatch])

  // HCP Selection handler
  const handleSelectHcp = (id) => {
    dispatch(selectHcp(id))
    dispatch(fetchInteractions(id))
    dispatch(fetchFollowups(id))
    setSearchQuery('')
    setShowDropdown(false)
  }

  // Handle manual form inputs
  const handleFormChange = (field, value) => {
    dispatch(updateFormField({ field, value }))
  }

  // Handle manual form submission
  const handleFormSubmit = (e) => {
    e.preventDefault()
    if (!selectedHcpId) return
    
    dispatch(submitInteraction({
      id: editingInteractionId,
      data: activeForm
    }))
  }

  // Handle manual followup toggling
  const handleFollowupToggle = (id, currentStatus) => {
    const nextStatus = currentStatus === 'pending' ? 'completed' : 'pending'
    dispatch(toggleFollowup({ id, nextStatus, hcpId: selectedHcpId }))
  }

  // Handle chat message sending
  const handleSendChat = (e) => {
    e.preventDefault()
    if (!chatInput.trim()) return

    const userMsg = chatInput.trim()
    dispatch(addUserMessage(userMsg))
    setChatInput('')

    // Format chat history for endpoint
    const historyPayload = chats.map(c => ({
      sender: c.sender,
      text: c.text
    }))

    dispatch(sendChatMessage({
      message: userMsg,
      hcpId: selectedHcpId,
      history: historyPayload
    }))
  }

  // Suggestion chips helper
  const handleSuggestionClick = (text) => {
    setChatInput(text)
  }

  // Get active HCP details helper
  const activeHcp = hcps.find(h => h.id === selectedHcpId)

  // Filtered HCPs for search bar
  const filteredHcps = hcps.filter(h => 
    h.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    h.specialty.toLowerCase().includes(searchQuery.toLowerCase()) ||
    h.clinic_name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // Suggestion options for chips
  const suggestionChips = activeHcp ? [
    `Details for CardioShield`,
    `Discussed NeuroMax. Phone Call. Met with secretary.`,
    `Met Dr. ${activeHcp.name.split(' ').pop()} today. Discussed GlycoBlock. In-person. Scheduled a follow-up for next week to email clinical reprint.`,
    `search Sarah`
  ] : [
    `search Chen`,
    `search Jenkins`,
    `details CardioShield`
  ]

  return (
    <div className="app-container">
      {/* Toast Notifications */}
      {successMessage && (
        <div className="notification-toast success">
          <CheckCircle />
          <span className="toast-msg">{successMessage}</span>
        </div>
      )}
      {error && (
        <div className="notification-toast error">
          <AlertCircle />
          <span className="toast-msg">{error}</span>
        </div>
      )}

      {/* App Header */}
      <header className="app-header">
        <div className="logo-section">
          <div className="logo-icon">🩺</div>
          <div className="logo-text">
            <span>Life Sciences</span>
            <h1>AI-First CRM</h1>
          </div>
        </div>

        {/* HCP Selector */}
        <div className="hcp-selector-wrapper">
          <div className="search-input-container">
            <Search className="search-icon" />
            <input
              type="text"
              placeholder="Search HCP by name, clinic, or specialty..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value)
                setShowDropdown(true)
              }}
              onFocus={() => setShowDropdown(true)}
              className="hcp-search-input"
            />
            {showDropdown && searchQuery && (
              <div className="search-results-dropdown">
                {filteredHcps.length > 0 ? (
                  filteredHcps.map(h => (
                    <div
                      key={h.id}
                      onClick={() => handleSelectHcp(h.id)}
                      className={`search-result-item ${selectedHcpId === h.id ? 'selected' : ''}`}
                    >
                      <span className="result-name">{h.name}</span>
                      <span className="result-meta">{h.specialty} • {h.clinic_name}</span>
                    </div>
                  ))
                ) : (
                  <div style={{ padding: '12px', textAlign: 'center', color: 'var(--text-muted)' }}>
                    No Healthcare Professionals found
                  </div>
                )}
              </div>
            )}
          </div>

          {activeHcp && (
            <div className="active-hcp-badge">
              <User style={{ width: 14, height: 14 }} />
              <span>{activeHcp.name} ({activeHcp.specialty})</span>
            </div>
          )}
        </div>
      </header>

      {/* Main Split Screen Area */}
      <main className="main-workspace">
        
        {/* Left Panel: Conversational AI Agent */}
        <section className="panel">
          <div className="panel-header">
            <div className="panel-title">
              <MessageSquare />
              <h2>AI Agent Assistant</h2>
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Model: Groq gemma2-9b-it
            </span>
          </div>

          <div className="chat-messages">
            {chats.map((msg, index) => (
              <div key={index} className={`message-bubble ${msg.sender}`}>
                <p style={{ margin: 0 }}>{msg.text}</p>
                <span className="msg-time">
                  {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
            ))}
            
            {chatLoading && (
              <div className="typing-indicator">
                <div className="typing-dot" />
                <div className="typing-dot" />
                <div className="typing-dot" />
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Suggested Prompts */}
          <div className="chat-suggestions">
            {suggestionChips.map((text, i) => (
              <button
                key={i}
                onClick={() => handleSuggestionClick(text)}
                className="chat-suggestion-chip"
              >
                {text.length > 50 ? `${text.substring(0, 48)}...` : text}
              </button>
            ))}
          </div>

          {/* Input form */}
          <form onSubmit={handleSendChat} className="chat-input-bar">
            <input
              type="text"
              placeholder="Tell the AI what happened during the meeting..."
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              className="chat-input"
              disabled={chatLoading}
            />
            <button
              type="submit"
              className="send-button"
              disabled={chatLoading || !chatInput.trim()}
            >
              <Send style={{ width: 18, height: 18 }} />
            </button>
          </form>
        </section>

        {/* Right Panel: Structured CRM Logs & Product Details */}
        <section className="panel">
          <div className="tab-container">
            <button
              onClick={() => setActiveTab('form')}
              className={`tab-btn ${activeTab === 'form' ? 'active' : ''}`}
            >
              <ClipboardList style={{ width: 16, height: 16 }} />
              Log Interaction
            </button>
            
            <button
              onClick={() => setActiveTab('timeline')}
              className={`tab-btn ${activeTab === 'timeline' ? 'active' : ''}`}
            >
              <History style={{ width: 16, height: 16 }} />
              Timeline ({interactions.length})
            </button>

            <button
              onClick={() => setActiveTab('followups')}
              className={`tab-btn ${activeTab === 'followups' ? 'active' : ''}`}
            >
              <Calendar style={{ width: 16, height: 16 }} />
              Follow-ups ({followups.filter(f => f.status === 'pending').length})
            </button>

            <button
              onClick={() => setActiveTab('reference')}
              className={`tab-btn ${activeTab === 'reference' ? 'active' : ''}`}
            >
              <BookOpen style={{ width: 16, height: 16 }} />
              Drug Catalog
            </button>
          </div>

          <div className="panel-content-scroll">
            
            {/* 1. Structured Log Form */}
            {activeTab === 'form' && (
              <div>
                {editingInteractionId && (
                  <div style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    background: 'rgba(162, 0, 255, 0.1)',
                    border: '1px solid rgba(162, 0, 255, 0.3)',
                    padding: '8px 16px',
                    borderRadius: 'var(--radius-sm)',
                    marginBottom: '16px',
                    fontSize: '0.85rem'
                  }}>
                    <span style={{ color: 'hsl(265, 80%, 75%)', fontWeight: '500' }}>
                      ⚡ Editing Log #{editingInteractionId}
                    </span>
                    <button
                      onClick={() => dispatch(clearEditing())}
                      className="edit-btn"
                      style={{ textDecoration: 'none' }}
                    >
                      Cancel Edit
                    </button>
                  </div>
                )}
                
                {selectedHcpId ? (
                  <form onSubmit={handleFormSubmit} className="structured-form">
                    <div className="form-grid">
                      <div className="form-group">
                        <label className="form-label">Active HCP</label>
                        <input
                          type="text"
                          className="form-input"
                          value={activeHcp ? `${activeHcp.name} (${activeHcp.specialty})` : ''}
                          disabled
                        />
                      </div>
                      
                      <div className="form-group">
                        <label className="form-label">Interaction Type</label>
                        <select
                          value={activeForm.interaction_type}
                          onChange={(e) => handleFormChange('interaction_type', e.target.value)}
                          className="form-select"
                          required
                        >
                          <option value="In-person">In-person Meeting</option>
                          <option value="Video Call">Video Call</option>
                          <option value="Phone Call">Phone Call</option>
                          <option value="Email">Email</option>
                        </select>
                      </div>

                      <div className="form-group full-width">
                        <label className="form-label">Products Discussed</label>
                        <input
                          type="text"
                          placeholder="e.g. CardioShield, GlycoBlock (comma-separated)"
                          value={activeForm.products_discussed}
                          onChange={(e) => handleFormChange('products_discussed', e.target.value)}
                          className="form-input"
                        />
                        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                          Tip: Available products include CardioShield, NeuroMax, GlycoBlock, OncoVane.
                        </span>
                      </div>

                      <div className="form-group full-width">
                        <label className="form-label">Summary / Key Discussions</label>
                        <textarea
                          placeholder="Summarize key clinical trials, feedback or objections discussed..."
                          value={activeForm.summary}
                          onChange={(e) => handleFormChange('summary', e.target.value)}
                          className="form-textarea"
                          required
                        />
                      </div>

                      <div className="form-group full-width">
                        <label className="checkbox-group">
                          <input
                            type="checkbox"
                            checked={activeForm.follow_up_required}
                            onChange={(e) => handleFormChange('follow_up_required', e.target.checked)}
                          />
                          <div className="checkbox-custom" />
                          <span className="form-label" style={{ margin: 0, textTransform: 'none', fontSize: '0.85rem' }}>
                            Follow-up Action Required
                          </span>
                        </label>
                      </div>

                      {activeForm.follow_up_required && (
                        <>
                          <div className="form-group">
                            <label className="form-label">Follow-up Date</label>
                            <input
                              type="date"
                              value={activeForm.follow_up_date}
                              onChange={(e) => handleFormChange('follow_up_date', e.target.value)}
                              className="form-input"
                              required={activeForm.follow_up_required}
                            />
                          </div>
                          
                          <div className="form-group">
                            <label className="form-label">Follow-up Task Description</label>
                            <input
                              type="text"
                              placeholder="e.g. Email CardioShield clinical trial reprints"
                              value={activeForm.follow_up_notes}
                              onChange={(e) => handleFormChange('follow_up_notes', e.target.value)}
                              className="form-input"
                              required={activeForm.follow_up_required}
                            />
                          </div>
                        </>
                      )}
                    </div>

                    <div className="form-actions">
                      <button
                        type="button"
                        onClick={() => {
                          if (editingInteractionId) {
                            dispatch(clearEditing())
                          } else {
                            handleFormChange('summary', '')
                            handleFormChange('products_discussed', '')
                            handleFormChange('follow_up_required', false)
                          }
                        }}
                        className="btn btn-secondary"
                      >
                        Reset
                      </button>
                      <button type="submit" className="btn btn-primary" disabled={loading}>
                        {editingInteractionId ? 'Save Changes' : 'Log Interaction'}
                      </button>
                    </div>
                  </form>
                ) : (
                  <div className="empty-placeholder">
                    <ClipboardList />
                    <h3>No HCP Selected</h3>
                    <p>Search and select a healthcare professional in the header to log an interaction.</p>
                  </div>
                )}
              </div>
            )}

            {/* 2. Timeline & History */}
            {activeTab === 'timeline' && (
              <div>
                {selectedHcpId ? (
                  interactions.length > 0 ? (
                    <div className="timeline">
                      {interactions.map(item => (
                        <div key={item.id} className="timeline-item">
                          <div className="timeline-dot" />
                          <div className="timeline-card">
                            <div className="timeline-header">
                              <span className="timeline-type-badge">{item.interaction_type}</span>
                              <span className="timeline-date">
                                {new Date(item.interaction_date).toLocaleDateString([], {
                                  year: 'numeric',
                                  month: 'short',
                                  day: 'numeric',
                                  hour: '2-digit',
                                  minute: '2-digit'
                                })}
                              </span>
                            </div>
                            
                            <p className="timeline-summary">{item.summary}</p>
                            
                            {item.follow_up_required && (
                              <div className="timeline-follow-up-alert">
                                <Calendar style={{ width: 14, height: 14 }} />
                                <span>
                                  Follow-up: <strong>{item.follow_up_notes}</strong> due by {item.follow_up_date}
                                </span>
                              </div>
                            )}

                            <div className="timeline-footer">
                              <div className="discussed-drugs-chips">
                                {item.products_discussed ? (
                                  item.products_discussed.split(',').map((p, idx) => (
                                    <span key={idx} className="drug-chip">
                                      {p.trim()}
                                    </span>
                                  ))
                                ) : (
                                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                                    No products detailed
                                  </span>
                                )}
                              </div>
                              
                              <button
                                onClick={() => {
                                  dispatch(setEditingInteraction(item))
                                  setActiveTab('form')
                                }}
                                className="edit-btn"
                              >
                                <FileEdit style={{ width: 12, height: 12 }} />
                                Edit
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-placeholder">
                      <History />
                      <h3>No Past Interactions</h3>
                      <p>You haven't logged any meetings with Dr. {activeHcp?.name.split(' ').pop()} yet.</p>
                    </div>
                  )
                ) : (
                  <div className="empty-placeholder">
                    <History />
                    <h3>No HCP Selected</h3>
                    <p>Select a Healthcare Professional to view past interaction logs.</p>
                  </div>
                )}
              </div>
            )}

            {/* 3. Pending Follow-up Tasks */}
            {activeTab === 'followups' && (
              <div>
                {selectedHcpId ? (
                  followups.length > 0 ? (
                    <div className="followups-list">
                      {followups.map(item => (
                        <div key={item.id} className={`followup-card ${item.status}`}>
                          <div className="followup-info">
                            <span className="followup-desc">{item.task_description}</span>
                            <span className={`followup-date-badge ${new Date(item.due_date) < new Date() && item.status === 'pending' ? 'urgent' : ''}`}>
                              <Calendar style={{ width: 12, height: 12 }} />
                              Due: {item.due_date} {new Date(item.due_date) < new Date() && item.status === 'pending' ? '(Overdue)' : ''}
                            </span>
                          </div>
                          
                          <button
                            onClick={() => handleFollowupToggle(item.id, item.status)}
                            className={`followup-checkbox-btn ${item.status === 'completed' ? 'completed' : ''}`}
                            title={item.status === 'completed' ? 'Mark Pending' : 'Mark Completed'}
                          >
                            {item.status === 'completed' && '✓'}
                          </button>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-placeholder">
                      <Calendar />
                      <h3>All caught up!</h3>
                      <p>Dr. {activeHcp?.name.split(' ').pop()} has no pending follow-up tasks.</p>
                    </div>
                  )
                ) : (
                  <div className="empty-placeholder">
                    <Calendar />
                    <h3>No HCP Selected</h3>
                    <p>Select a Healthcare Professional to view follow-ups.</p>
                  </div>
                )}
              </div>
            )}

            {/* 4. Drug Prescribing Reference */}
            {activeTab === 'reference' && (
              <div className="products-tab-grid">
                {products.map(prod => (
                  <div key={prod.id} className="product-detail-card">
                    <div className="product-header-row">
                      <div className="product-name-title">
                        {prod.name}
                        <span>Detail Aid</span>
                      </div>
                      <span className="therapeutic-area-badge">{prod.therapeutic_area}</span>
                    </div>
                    <div className="product-body">
                      <p>{prod.description}</p>
                      <div className="product-prescribing-info">
                        <h4>Prescribing Guidelines</h4>
                        <p>{prod.prescribing_info}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

          </div>
        </section>

      </main>
    </div>
  )
}
