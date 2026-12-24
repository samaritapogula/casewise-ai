import React, { useEffect, useRef, useState } from 'react';
import { createContinuousSpeech } from './continuousSpeech';
import CaseFilePanel from './CaseFilePanel';
import LegalPlanPanel from './LegalPlanPanel';
import DocumentChooser, { documentTypes } from './DocumentChooser';
import DocumentExtraFields from './DocumentExtraFields';
import Phase4Guidance, { ArgumentOutline } from './Phase4Guidance';
import {
  ArrowLeft, ArrowRight, ChevronDown, ChevronUp, Download, ExternalLink, FileText,
  LoaderCircle, Mic, MicOff, RotateCcw, Scale, Send, ShieldAlert, X,
} from 'lucide-react';

const MAX_MESSAGES = 60; // Same limit as Request.messages in backend/main.py.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const options = [
  { value: 'auto', label: 'Auto-detect' },
  { value: 'property', label: 'Property & rental' },
  { value: 'consumer', label: 'Consumer & refunds' },
  { value: 'employment', label: 'Employment & salary' },
  { value: 'contract', label: 'Contract & payments' },
];
const DEFAULT_WELCOME = "Hello! I'm CaseWise AI. Describe an everyday civil dispute in your own words. I'll help organize the facts and ask about missing details.";
const fieldConfig = [
  ['location', 'City / state', 'e.g. Kanpur, Uttar Pradesh'],
  ['counterparty', 'Other party', 'e.g. landlord / company'],
  ['amount', 'Amount in dispute', 'e.g. ₹25,000'],
  ['event_date', 'Important date', 'e.g. 2 October 2026'],
  ['evidence', 'Evidence available', 'e.g. receipts, emails, agreement'],
  ['desired_resolution', 'What you want', 'e.g. full refund / unpaid salary'],
];
const sampleCases = [
  { text: 'My landlord has not returned my ₹25,000 deposit after I moved out of my rented flat. I have a rental agreement and bank-transfer proof.', label: 'Rental deposit' },
  { text: 'I ordered a laptop online for ₹48,000. It arrived damaged, and the seller has not responded to my refund requests. I have the order invoice.', label: 'Online refund' },
  { text: 'My employer has not paid two months of my salary after I resigned. I have payslips, my offer letter and email reminders.', label: 'Unpaid salary' },
  { text: 'A client has not paid my ₹30,000 invoice even though I completed the agreed website project. I have an email agreement and proof of delivery.', label: 'Client payment' },
];
const initialMessages = [{ role: 'assistant', content: DEFAULT_WELCOME }];
const emptyProfile = Object.fromEntries(fieldConfig.map(([key]) => [key, '']));

const keyFacts = [
  ['user_role', 'You are'], ['counterparty', 'Other party'], ['amount', 'Amount'],
  ['event_date', 'Date'], ['location', 'Place'], ['desired_resolution', 'You want'],
];

function Fold({ id, title, note, open, onToggle, children }) {
  return <section className="fold" id={`fold-${id}`}>
    <h3><button type="button" aria-expanded={open} onClick={() => onToggle(open ? '' : id)}>
      <span>{title}{note && <small>{note}</small>}</span>{open ? <ChevronUp size={20}/> : <ChevronDown size={20}/>}
    </button></h3>
    {open && <div className="fold-body">{children}</div>}
  </section>;
}

function LawyerWarning({ analysis }) {
  if (!analysis?.needs_lawyer) return null;
  return <div className="lawyer-warning" role="alert"><ShieldAlert size={22}/><div>
    <strong>See a lawyer first</strong><p>{analysis.safety_flags[0]}</p>
  </div></div>;
}

export default function App() {
  const [category, setCategory] = useState('auto');
  const [listening, setListening] = useState(false);
  const [transcriptOpen, setTranscriptOpen] = useState(false);
  const [transcriptDraft, setTranscriptDraft] = useState('');
  const [transcriptInterim, setTranscriptInterim] = useState('');
  const [voiceError, setVoiceError] = useState('');
  const [speechStatus, setSpeechStatus] = useState('');
  const speechRef = useRef(null);
  const [documentType, setDocumentType] = useState('request');
  const [argument, setArgument] = useState('');
  const [practiceResult, setPracticeResult] = useState(null);
  const [practicing, setPracticing] = useState(false);
  const [practiceError, setPracticeError] = useState('');
  const [messages, setMessages] = useState(initialMessages);
  const [input, setInput] = useState('');
  const [profile, setProfile] = useState(emptyProfile);
  const [analysis, setAnalysis] = useState(null);
  const [openSection, setOpenSection] = useState('');
  const [busy, setBusy] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');
  const [caseOpen, setCaseOpen] = useState(false); // Phones only: the case file covers the chat.
  const [apiStatus, setApiStatus] = useState(null);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [draftProfile, setDraftProfile] = useState({ ...emptyProfile, sender_name: '', sender_contact: '' });
  const [draftFacts, setDraftFacts] = useState('');
  const [draftConfirmed, setDraftConfirmed] = useState(false);
  const [reviewError, setReviewError] = useState('');
  const [draftPreview, setDraftPreview] = useState('');
  const [previewBusy, setPreviewBusy] = useState(false);
  const [draftPreviewEdited, setDraftPreviewEdited] = useState(false);
  const [documentGuidance, setDocumentGuidance] = useState(null);
  const [guidanceBusy, setGuidanceBusy] = useState(false);
  const [guidanceError, setGuidanceError] = useState('');
  const [argumentOutline, setArgumentOutline] = useState(null);
  const [argumentBusy, setArgumentBusy] = useState(false);
  const [argumentError, setArgumentError] = useState('');
  const bottom = useRef(null);
  const textarea = useRef(null);
  const caseBar = useRef(null);
  const backToChat = useRef(null);
  const letterOpener = useRef(null);
  const [caseCorrections, setCaseCorrections] = useState({});
  const [contextCorrections, setContextCorrections] = useState({});
  const [caseTimelineEdits, setCaseTimelineEdits] = useState(null);
  const [caseEvidenceEdits, setCaseEvidenceEdits] = useState(null);
  const [caseStory, setCaseStory] = useState('');
  const [storyTouched, setStoryTouched] = useState(false);
  const [caseReviewed, setCaseReviewed] = useState(false);
  const [askedFields, setAskedFields] = useState([]);
  const [resolvedIssues, setResolvedIssues] = useState([]);
  const [caseExportBusy, setCaseExportBusy] = useState(false);
  const [caseError, setCaseError] = useState('');
  const [completedActions, setCompletedActions] = useState({});
  const [planReviewed, setPlanReviewed] = useState(false);
  const [planExporting, setPlanExporting] = useState(false);
  const [planError, setPlanError] = useState('');
  const caseId = useRef('CW-' + Math.random().toString(36).slice(2, 11).toUpperCase());
  const sentMessages = messages.filter(m => m.role === 'user');
  const aiSuggestion = analysis?.summary?.ai_extracted_case || null;
  useEffect(() => { setDraftPreview(''); setDraftPreviewEdited(false); }, [draftProfile, draftFacts, documentType]);
  // Not on every edit: each check counts against the visitor's requests per minute.
  useEffect(() => {
    const controller = new AbortController();
    refreshDocumentGuidance(controller.signal);
    return () => controller.abort();
  }, [reviewOpen, documentType, draftConfirmed]);

  function casePayload(nextMessages = messages, other = {}) {
    return {
      messages: nextMessages,
      profile,
      category,
      case_id: caseId.current,
      case_overrides: caseCorrections,
      context_overrides: contextCorrections,
      timeline_edits: caseTimelineEdits,
      evidence_edits: caseEvidenceEdits,
      asked_fields: askedFields,
      resolved_issues: resolvedIssues,
      story_override: storyTouched ? caseStory : '',
      reviewed: caseReviewed,
      ai_suggestion: aiSuggestion,
      completed_actions: completedActions,
      plan_reviewed: planReviewed,
      ...other,
    };
  }

  function markCaseChanged() {
    setCaseReviewed(false);
    setPlanReviewed(false);
    setCaseError('');
    setPlanError('');
    setArgumentOutline(null);
  }

  async function saveCaseEdits() {
    if (!sentMessages.length || busy) return;
    setBusy(true);
    setCaseError('');
    try {
      const result = await fetch(API_BASE + '/api/case-file', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(casePayload()),
      });
      const data = await result.json();
      if (!result.ok) throw new Error(data.detail || 'Could not update the case file.');
      const followup = await fetch(API_BASE + '/api/legal-plan', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify(casePayload()),
      });
      const updatedPlan = followup.ok ? await followup.json() : null;
      setAnalysis(current => current ? {...current, case_file:data, legal_plan:updatedPlan || current.legal_plan} : current);
    } catch (err) { setCaseError(err.message || 'Could not update the case file.'); }
    finally { setBusy(false); }
  }

  async function refreshLegalPlan() {
    if (!sentMessages.length || busy) return;
    setBusy(true); setPlanError('');
    try {
      const response = await fetch(API_BASE + '/api/legal-plan', {
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(casePayload()),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Unable to refresh legal guidance.');
      setAnalysis(current=>current?{...current,legal_plan:data}:current);
    } catch(err) {setPlanError(err.message || 'Unable to refresh legal guidance.');}
    finally {setBusy(false);}
  }

  async function downloadLegalPlan() {
    if (!sentMessages.length || !planReviewed || planExporting) return;
    setPlanExporting(true);setPlanError('');
    try {
      const response=await fetch(API_BASE+'/api/legal-plan/export',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(casePayload(messages,{plan_reviewed:true})),
      });
      if (!response.ok) {
        const data=await response.json();
        throw new Error(data.detail || 'Could not generate action plan PDF.');
      }
      const blob=await response.blob();
      const url=URL.createObjectURL(blob);
      const a=document.createElement('a');
      a.href=url;a.download='CaseWise-AI-Action-Plan.pdf';a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1500);
    } catch(err) {setPlanError(err.message || 'Could not generate action plan PDF.');}
    finally {setPlanExporting(false);}
  }

  async function exportCase(format) {
    if (!sentMessages.length || !caseReviewed || !caseStory.trim() || caseExportBusy) return;
    setCaseExportBusy(true);
    setCaseError('');
    try {
      const res = await fetch(API_BASE + '/api/case-export', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(casePayload(messages, {story_override:caseStory, reviewed:true, export_format:format})),
      });
      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || 'Could not export the case file.');
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = 'CaseWise-Case-File.' + format;
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
    } catch (err) { setCaseError(err.message || 'Could not export the case file.'); }
    finally { setCaseExportBusy(false); }
  }


  useEffect(() => {
    fetch(`${API_BASE}/api/health`).then(r => r.ok ? r.json() : Promise.reject()).then(setApiStatus).catch(() => setApiStatus({ status: 'offline' }));
  }, []);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [messages, busy]);
  useEffect(() => () => { speechRef.current?.cancel(); }, []);
  useEffect(() => {
    if (openSection) document.getElementById(`fold-${openSection}`)?.scrollIntoView({ block: 'start' });
  }, [openSection]);
  useEffect(() => {
    if (!caseOpen) return undefined;
    backToChat.current?.focus();
    const wide = window.matchMedia('(min-width: 781px)');
    const close = () => setCaseOpen(false);
    wide.addEventListener('change', close);
    return () => { wide.removeEventListener('change', close); caseBar.current?.focus(); };
  }, [caseOpen]);
  useEffect(() => {
    if (!reviewOpen) return undefined;
    return () => letterOpener.current?.focus();
  }, [reviewOpen]);
  useEffect(() => {
    if (!caseOpen && !reviewOpen) return undefined;
    const onKey = event => {
      if (event.key !== 'Escape' || downloading) return;
      if (reviewOpen) setReviewOpen(false); else setCaseOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [caseOpen, reviewOpen, downloading]);

  async function callAnalyze(next, addReply = true, formProfile = profile, formCategory = category) {
    setBusy(true); setError('');
    try {
      const response = await fetch(`${API_BASE}/api/analyze`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(casePayload(next, { category:formCategory, profile:formProfile, reviewed:false })),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Analysis request failed.');
      setAnalysis(data);
      if (!storyTouched) setCaseStory(data.case_file?.narrative?.text || '');
      if (addReply) {
        setMessages([...next, { role: 'assistant', content: data.assistant_message }]);
        const asked = data.case_file?.next_question?.field;
        if (asked) setAskedFields(fields => fields.includes(asked) ? fields : [...fields, asked]);
      }
      return true;
    } catch (e) { setError(e.message || 'Could not connect to the backend.'); return false; }
    finally { setBusy(false); }
  }

  function toggleVoice() {
    if (listening) { speechRef.current?.stop(); return; }
    if (busy) return;
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      setVoiceError('This browser does not support speech recognition. Use typed input or try Chrome.');
      setTranscriptOpen(true);
      return;
    }
    speechRef.current?.cancel();
    setTranscriptDraft('');
    setTranscriptInterim('');
    setSpeechStatus('');
    setVoiceError('');
    setTranscriptOpen(true);
    const controller = createContinuousSpeech({
      Recognition,
      lang: 'en-IN',
      onTranscript: setTranscriptDraft,
      onInterim: setTranscriptInterim,
      onListening: setListening,
      onError: setVoiceError,
      onStatus: setSpeechStatus,
    });
    speechRef.current = controller;
    controller.start();
  }

  function useTranscription() {
    const transcript = transcriptDraft.trim();
    if (!transcript || listening) return;
    const text = [input.trim(), transcript].filter(Boolean).join(' ');
    if (text.length > 2000) {
      setVoiceError('The combined message exceeds 2,000 characters. Please shorten the transcription first.');
      return;
    }
    setInput(text);
    setTranscriptOpen(false);
    setTranscriptDraft('');
    setTranscriptInterim('');
    setVoiceError('');
    textarea.current?.focus();
  }

  function discardTranscription() {
    speechRef.current?.cancel();
    speechRef.current = null;
    setListening(false);
    setSpeechStatus('');
    setTranscriptOpen(false);
    setTranscriptDraft('');
    setTranscriptInterim('');
    setVoiceError('');
  }
  async function prepareArgument() {
    if (!sentMessages.length || argumentBusy || analysis?.needs_lawyer) return;
    setArgumentBusy(true); setArgumentError('');
    try {
      const response=await fetch(`${API_BASE}/api/argument-outline`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(casePayload(messages))});
      const data=await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not build the argument outline.');
      setArgumentOutline(data);
    } catch(e) {setArgumentError(e.message || 'Argument outline unavailable.');}
    finally {setArgumentBusy(false);}
  }
  async function practice() {
    if (!sentMessages.length || analysis?.needs_lawyer || argument.trim().length < 10 || practicing) return;
    setPracticing(true); setPracticeError(''); setPracticeResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/practice`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages, category, profile, argument, ai_suggestion: aiSuggestion }) });
      const result = await res.json();
      if (!res.ok) throw new Error(result.detail || 'Argument practice failed.');
      setPracticeResult(result);
    } catch (e) { setPracticeError(e.message || 'Argument practice failed.'); }
    finally { setPracticing(false); }
  }
  function onSend(event) {
    event?.preventDefault();
    const value = input.trim();
    if (!value || busy) return;
    if (messages.length + 2 > MAX_MESSAGES) { // This message and its reply must both fit.
      setError('This conversation has reached its length limit. You can still edit and export your case, or press Reset to start a new one.');
      return;
    }
    const next = [...messages, { role: 'user', content: value }];
    setCaseReviewed(false);
    setPlanReviewed(false);
    setArgumentOutline(null);
    setMessages(next);
    setInput('');
    callAnalyze(next);
  }
  function reset() {
    setMessages(initialMessages); setInput(''); setAnalysis(null); setProfile(emptyProfile);
    setDocumentGuidance(null); setDraftPreviewEdited(false); setArgumentOutline(null); setGuidanceError(''); setArgumentError('');
    setCategory('auto'); setError(''); setOpenSection(''); setReviewOpen(false); setDraftConfirmed(false);
    discardTranscription(); setMessages(initialMessages); setArgument(''); setPracticeResult(null); setPracticeError(''); setDocumentType('request');
    setCaseCorrections({}); setContextCorrections({}); setCaseTimelineEdits(null); setCaseEvidenceEdits(null);
    setCaseStory(''); setStoryTouched(false); setCaseReviewed(false);
    setAskedFields([]); setResolvedIssues([]); setCaseError('');
    setCompletedActions({}); setPlanReviewed(false); setPlanError('');
    caseId.current = 'CW-' + Math.random().toString(36).slice(2, 11).toUpperCase();
  }
  function openDraftReview(chosenType = 'request') {
    if (!analysis || analysis.needs_lawyer || busy) return;
    setDocumentType(documentTypes.some(item => item.value === chosenType) ? chosenType : 'request');
    const autoFields = analysis.profile_used || {};
    const caseFacts = analysis.case_file?.facts || {};
    const corrected = Object.fromEntries(fieldConfig.map(([key]) => [
      key, profile[key]?.trim() || caseFacts[key]?.value || autoFields[key] || '',
    ]));
    setDraftProfile({ ...emptyProfile, ...autoFields, ...corrected, sender_name: '', sender_contact: '', recipient_name: '', prior_contact: '', office_action: '', received_communication: '', reply_points: '', assistance_requested: '' });
    setDraftFacts(caseStory.trim() || analysis.case_file?.narrative?.text || analysis.summary.draft_facts || '');
    setDraftConfirmed(false);
    setReviewError('');
    setDraftPreview(''); setDraftPreviewEdited(false); setDocumentGuidance(null);
    letterOpener.current = document.activeElement;
    setReviewOpen(true);
  }
  const essentialFields = ['counterparty', 'location', 'event_date', 'desired_resolution'];
  const draftMissing = essentialFields.filter(key => !draftProfile[key]?.trim());

  async function refreshDocumentGuidance(signal) {
    if (!reviewOpen) return;
    setGuidanceBusy(true); setGuidanceError('');
    try {
      const resp=await fetch(`${API_BASE}/api/document-intelligence`,{
        method:'POST',headers:{'Content-Type':'application/json'},signal,
        body:JSON.stringify(casePayload(messages, {document_type:documentType,
          profile:{...draftProfile,facts_narrative:draftFacts},story_override:draftFacts,reviewed:draftConfirmed}))});
      const data=await resp.json();
      if (!resp.ok) throw new Error(data.detail || 'Could not refresh readiness.');
      if (!signal?.aborted) setDocumentGuidance(data);
    } catch(e) {if (!signal?.aborted) setGuidanceError(e.message || 'Could not refresh readiness.');}
    finally {if (!signal?.aborted) setGuidanceBusy(false);}
  }
  async function previewDraft() {
    if (!sentMessages.length || previewBusy || downloading || analysis?.needs_lawyer || !draftConfirmed || draftMissing.length || !draftFacts.trim()) return;
    setPreviewBusy(true); setReviewError('');
    try {
      const response = await fetch(`${API_BASE}/api/draft-preview`, {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ messages, category, ai_suggestion: aiSuggestion,
          profile: {...draftProfile, facts_narrative:draftFacts},
          confirmed:true, document_type:documentType }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Could not preview this draft.');
      setDraftPreview(result.draft || ''); setDraftPreviewEdited(false);
    } catch(err) { setReviewError(err.message || 'Could not preview this draft.'); }
    finally { setPreviewBusy(false); }
  }

  async function downloadDraft() {
    if (!sentMessages.length || downloading || analysis?.needs_lawyer || !draftConfirmed || draftMissing.length || !draftFacts.trim() || !draftPreview.trim()) return;
    setDownloading(true); setError(''); setReviewError('');
    try {
      const safeProfile = { ...draftProfile, facts_narrative: draftFacts };
      const response = await fetch(`${API_BASE}/api/draft`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages, category, ai_suggestion: aiSuggestion, profile: safeProfile, confirmed: true, document_type: documentType,
          edited_draft: draftPreviewEdited ? draftPreview : '' }),
      });
      if (!response.ok) {
        const details = await response.json();
        throw new Error(details.detail || 'Could not generate draft.');
      }
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = objectUrl;
      link.download = `CaseWise-AI-${documentType}-draft.pdf`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(objectUrl), 1500);
      setProfile(draftProfile);
      setReviewOpen(false);
      await callAnalyze(messages, false, draftProfile, category);
    } catch (e) { setReviewError(e.message || 'PDF download failed.'); }
    finally { setDownloading(false); }
  }

  const file = analysis?.case_file;
  const started = sentMessages.length > 0;
  const stillAsking = file?.missing.length > 0 && file.next_question.field;
  const factCount = file ? `${file.completeness.completed} of ${file.completeness.total} facts` : '';
  const toCheck = file ? file.issues.filter(issue => !resolvedIssues.includes(issue.id)).length : 0;
  const fold = id => ({ id, open: openSection === id, onToggle: setOpenSection });
  const casePanel = mode => <CaseFilePanel mode={mode} file={file}
    profile={profile} onProfile={(key,value)=>{markCaseChanged();setProfile(p=>({...p,[key]:value}));}}
    contextCorrections={contextCorrections} onContext={(key,value)=>{markCaseChanged();setContextCorrections(p=>({...p,[key]:value}));}}
    corrections={caseCorrections} onCorrection={(key,value)=>{markCaseChanged();setCaseCorrections(p=>({...p,[key]:value}));}}
    timelineEdits={caseTimelineEdits} onTimeline={next=>{markCaseChanged();setCaseTimelineEdits(next);}}
    evidenceEdits={caseEvidenceEdits} onEvidence={next=>{markCaseChanged();setCaseEvidenceEdits(next);}}
    story={caseStory} onStory={next=>{markCaseChanged();setStoryTouched(true);setCaseStory(next);}}
    reviewed={caseReviewed} onReviewed={setCaseReviewed}
    resolvedIssues={resolvedIssues} onResolve={(id,checked)=>{markCaseChanged();setResolvedIssues(prev=>checked?[...new Set([...prev,id])]:prev.filter(x=>x!==id));}}
    onRefresh={saveCaseEdits} onExport={exportCase} exportBusy={caseExportBusy} saving={busy} error={caseError}/>;
  function answerInChat() {
    setCaseOpen(false);
    setTimeout(() => textarea.current?.focus()); // After the closing case file hands focus back.
  }

  return <div className="app-shell">
    <header className="topbar" inert={caseOpen || reviewOpen ? '' : undefined}>
      <div className="brand"><div className="brand-symbol"><Scale size={20}/></div><div className="brand-title">CaseWise <span>AI</span></div></div>
      {apiStatus && <div className={`status-pill ${apiStatus.status === 'ok' ? 'online' : 'offline'}`}><span className="status-dot"/>{apiStatus.status === 'ok' ? 'Connected' : "Can't reach the server"}</div>}
    </header>
    <main className="workspace" inert={reviewOpen ? '' : undefined}>
      <section className="chat-panel" aria-label="Chat" inert={caseOpen ? '' : undefined}>
        {!started && <div className="intro">
          <h1>Make sense of your legal situation</h1>
          <p>Describe a rent, refund, salary or payment problem. CaseWise sorts the facts, shows what's missing and helps you prepare a letter.</p>
        </div>}
        <div className="chat-options">
          <label><span>Type of issue</span><select aria-label="Type of issue" value={category} onChange={e => { const selected = e.target.value; setCategory(selected); markCaseChanged(); setCompletedActions({}); if (started && !busy) callAnalyze(messages, false, profile, selected); }}>{options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}</select></label>
          {analysis && <small>{analysis.mode === 'gemini-assisted' ? 'AI-assisted' : 'Guided demo'}</small>}
          <button type="button" className="ghost-action" title="Start a new conversation" onClick={reset}><RotateCcw size={16}/> Reset</button>
        </div>
        <LawyerWarning analysis={analysis}/>
        <div className="chat-stream" aria-live="polite">
          {messages.map((m,i) => <div className={`chat-message ${m.role}`} key={i}><span className="sr-only">{m.role === 'assistant' ? 'CaseWise AI:' : 'You:'}</span><p>{m.content}</p></div>)}
          {busy && <div className="chat-message assistant"><p className="loading-text"><LoaderCircle size={16} className="spin"/> Reviewing the facts...</p></div>}
          {messages.length === 1 && <div className="samples"><span>Or try an example</span><div className="sample-list">{sampleCases.map(s => <button type="button" key={s.label} onClick={() => { setInput(s.text); textarea.current?.focus(); }}>{s.label}</button>)}</div></div>}
          <div ref={bottom}/>
        </div>
        {error && <div className="error-box" role="alert"><ShieldAlert size={18}/> {error}</div>}
        {transcriptOpen && <section className="transcript-review" aria-label="Review voice transcription">
          <div className="transcript-title"><Mic size={16}/><strong>Review voice transcription</strong><span>{listening ? (speechStatus || 'Listening…') : 'Not recording'}</span></div>
          <label htmlFor="casewise-transcription">Speech is transcribed in English. Short pauses are fine; press Stop recording when finished. Then correct any errors before adding the transcription.</label>
          <textarea id="casewise-transcription" rows={3} maxLength={2000} value={transcriptDraft} readOnly={listening} onChange={e => setTranscriptDraft(e.target.value)} placeholder={listening ? 'Speak now — pauses will not submit your recording…' : 'Speech will appear here if recognized.'} />
          {transcriptInterim && <p className="interim-text" aria-live="polite">Hearing: {transcriptInterim}</p>}
          {voiceError && <p className="voice-alert" role="alert">{voiceError}</p>}
          <div className="transcript-actions"><button type="button" onClick={discardTranscription}>Discard</button>{listening && <button type="button" className="recording-stop" onClick={() => speechRef.current?.stop()}><MicOff size={14}/> Stop recording</button>}<button type="button" onClick={useTranscription} disabled={listening || !transcriptDraft.trim()}>Add to message for review</button></div>
        </section>}
        {analysis && <button type="button" ref={caseBar} className="case-bar" aria-expanded={caseOpen} onClick={() => setCaseOpen(true)}>
          <span>{analysis.needs_lawyer ? 'See a lawyer first' : `Your case: ${factCount}`}</span><span>Open <ChevronUp size={18}/></span>
        </button>}
        <form className="composer" onSubmit={onSend}>
          <textarea ref={textarea} aria-label="Your message" value={input} rows={2} maxLength={2000} placeholder="What happened, when, and what do you want?" onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); onSend(); } }}/>
          <button type="button" disabled={busy} aria-label={listening ? 'Stop microphone' : 'Start voice input'} aria-pressed={listening} title={listening ? 'Stop recording and review transcription' : 'Start continuous dictation in English'} onClick={toggleVoice} className={`voice-button ${listening ? 'recording' : ''}`}>{listening ? <MicOff size={20}/> : <Mic size={20}/>}</button>
          <button type="submit" aria-label="Send" disabled={!input.trim() || busy || listening} className="send-button"><Send size={18}/><span>Send</span></button>
        </form>
        <p className="footnote">Not legal advice. CaseWise AI is a demonstration tool for India, not a lawyer: check advice and deadlines with a professional. Your browser's speech provider may process audio; nothing is sent until you press Send.</p>
      </section>
      <aside className={`case-panel ${caseOpen ? 'open' : ''}`} aria-label="Your case file">
        <div className="case-back"><button type="button" ref={backToChat} onClick={() => setCaseOpen(false)}><ArrowLeft size={20}/> Back to chat</button></div>
        <div className="case-content">
          {!file ? <div className="empty-overview"><h2>Your case file</h2><p>Describe what happened in the chat. Your facts, what's missing and your next step will appear here.</p></div> : <>
            <div className="case-title"><h2>{file.subtype.code ? file.subtype.label : file.category_label}</h2><span>{factCount}</span></div>
            <LawyerWarning analysis={analysis}/>
            {!analysis.needs_lawyer && <div className="next-step">
              <h3>Your next step</h3>
              <p>{stillAsking ? file.next_question.text : 'Your basic facts are in. Check them, then prepare a letter.'}</p>
              {stillAsking ? <button type="button" onClick={answerInChat}>Answer in chat</button> : <button type="button" onClick={() => setOpenSection('letter')}>Prepare a letter</button>}
            </div>}
            <p className="case-story">{file.narrative.text}</p>
            <dl className="key-facts">
              {keyFacts.filter(([key]) => file.facts[key]?.value).map(([key,label]) => <div key={key}><dt>{label}</dt><dd>{file.facts[key].value}</dd></div>)}
              {file.evidence.length > 0 && <div><dt>Proof mentioned</dt><dd>{file.evidence.map(item => item.description).join(', ')}</dd></div>}
            </dl>
            {file.missing.length > 0 && <div className="still-missing"><p><strong>Still missing:</strong> {file.missing.map(item => item.label).join(', ')}</p><button type="button" className="text-button" onClick={() => setOpenSection('details')}>Add details</button></div>}
            <p className="case-muted">These are your own statements. Nothing has been checked or verified.</p>

            <div className="folds">
              <Fold {...fold('letter')} title="Prepare a letter"><DocumentChooser onChoose={openDraftReview} disabled={downloading || analysis.needs_lawyer || busy} recommendations={analysis.legal_plan?.document_recommendations}/></Fold>
              <Fold {...fold('plan')} title="Action plan" note={analysis.legal_plan?.stage?.title}><LegalPlanPanel plan={analysis.legal_plan}
                checked={completedActions} onCheck={(id,value) => setCompletedActions(prev => ({...prev,[id]:value}))}
                reviewed={planReviewed} onReviewed={setPlanReviewed}
                onExport={downloadLegalPlan} exporting={planExporting} error={planError}
                onRefresh={refreshLegalPlan} refreshing={busy}/></Fold>
              <Fold {...fold('timeline')} title="Timeline" note={`${file.timeline.length} ${file.timeline.length === 1 ? 'event' : 'events'}`}>{casePanel('timeline')}</Fold>
              <Fold {...fold('evidence')} title="Evidence" note={`${file.evidence.length} ${file.evidence.length === 1 ? 'item' : 'items'}`}>{casePanel('evidence')}</Fold>
              <Fold {...fold('details')} title="Add or correct details"><div className="details-tab"><p>Add only details you're comfortable sharing. They are used for your summary and letters.</p><div className="profile-fields">{fieldConfig.map(([key,label,hint]) => <label key={key}>{label}<input value={profile[key]} maxLength={250} placeholder={hint} onChange={e => {markCaseChanged();setProfile(p => ({ ...p, [key]: e.target.value }));}}/></label>)}</div><button type="button" className="update-button" disabled={busy} onClick={async () => { if (await callAnalyze(messages, false)) setOpenSection(''); }}>Update case file</button>{caseOpen && error && <p className="voice-alert" role="alert">{error}</p>}<p className="case-muted">Case text is not intentionally saved on the server. If Gemini is configured, conversational inputs are sent to its API.</p></div></Fold>
              <Fold {...fold('review')} title="Check everything and export" note={toCheck > 0 ? `${toCheck} to check` : ''}>{casePanel('review')}</Fold>
              <Fold {...fold('practice')} title="Practise your argument">
                <ArgumentOutline outline={argumentOutline} loading={argumentBusy} error={argumentError} onGenerate={prepareArgument}/>
                <div className="practice-card"><p>Try explaining your side. CaseWise AI will ask a respectful opposing-side question and suggest improvements. Not a prediction.</p><textarea aria-label="Your argument" maxLength={1600} rows={3} value={argument} onChange={e => setArgument(e.target.value)} placeholder="My position is... The evidence is..."/><button type="button" onClick={practice} disabled={analysis.needs_lawyer || argument.trim().length < 10 || practicing}>{practicing ? 'Thinking...' : 'Practise with AI'}</button>{practiceError && <p className="voice-alert" role="alert">{practiceError}</p>}{practiceResult && <div className="practice-result"><strong>Other side might ask</strong><p>{practiceResult.opponent_question}</p><strong>How to improve your argument</strong><p>{practiceResult.feedback}</p><small>{practiceResult.mode === 'guided-demo' ? 'Offline demo feedback' : 'Gemini-assisted practice; verify details'}</small></div>}</div>
              </Fold>
              <Fold {...fold('sources')} title="Official websites"><div className="source-list">{analysis.sources.map(src => <a key={src.id} href={src.url} target="_blank" rel="noopener noreferrer"><span><strong>{src.title}</strong><small>{src.description}</small></span><ExternalLink size={16}/></a>)}</div><p className="case-muted">{analysis.source_status}</p></Fold>
            </div>
            <div className="safety-card"><strong>Know the limits</strong>{analysis.safety_flags.map((flag,i) => <p key={i}>{flag}</p>)}</div>
          </>}
        </div>
      </aside>
    </main>
    {reviewOpen && <div className="review-overlay" role="presentation" onMouseDown={e => { if (e.target === e.currentTarget && !downloading) setReviewOpen(false); }}>
      <section className="review-dialog" role="dialog" aria-modal="true" aria-labelledby="review-heading">
        <div className="review-top"><div><h2 id="review-heading">Review your document draft</h2><p>Information suggested by the chat may be incomplete. Correct any facts below. This is an editable draft, not a formal notice or official filing.</p></div><button type="button" autoFocus className="review-close" aria-label="Close review" onClick={() => setReviewOpen(false)} disabled={downloading}><X size={19}/></button></div>
        <div className="review-body">
          <label className="review-label">Choose document type<select className="doc-type-select" value={documentType} onChange={e=>{setDocumentType(e.target.value);setDraftConfirmed(false)}}>{documentTypes.map(d=><option key={d.value} value={d.value}>{d.label}</option>)}</select><small>All options create a draft for review, never an official filing. Notice and reply drafts need legal review.</small></label>
          <label className="review-label">Your factual account (editable)<textarea rows={5} maxLength={4000} value={draftFacts} onChange={e => { setDraftFacts(e.target.value); setDraftConfirmed(false); }}/><small>PDF drafts are currently in English. Check any AI-suggested narrative, remove questions or unverified claims, and confirm wording before downloading.</small></label>
          <div className="review-grid">{fieldConfig.map(([key,label,hint]) => <label className="review-label" key={key}>{label}{essentialFields.includes(key) && <span className="field-required"> Required</span>}<input value={draftProfile[key] || ''} maxLength={250} placeholder={hint} onChange={e => { setDraftProfile(p => ({ ...p, [key]: e.target.value })); setDraftConfirmed(false); }}/></label>)}</div>
          <div className="review-grid">
            <label className="review-label">Intended recipient / authority (optional)<input value={draftProfile.recipient_name || ''} maxLength={180} placeholder={documentType === 'complaint' || documentType === 'application' ? 'e.g. relevant office or organization' : 'e.g. person or business'} onChange={e => {setDraftProfile(p=>({...p,recipient_name:e.target.value}));setDraftConfirmed(false);}}/><small>For complaints and applications, verify the appropriate office before submitting. Leave blank for a placeholder.</small></label>
            {[['sender_name','Your name (optional)'],['sender_contact','Your contact details (optional)']].map(([key,label]) => <label className="review-label" key={key}>{label}<input value={draftProfile[key] || ''} maxLength={180} placeholder="Leave blank to use a placeholder" onChange={e => { setDraftProfile(p => ({ ...p, [key]: e.target.value })); setDraftConfirmed(false); }}/></label>)}
          </div>
          <DocumentExtraFields type={documentType} values={draftProfile}
            onChange={(key,value)=>{setDraftProfile(prev=>({...prev,[key]:value}));setDraftConfirmed(false);}}/>
          <Phase4Guidance guidance={documentGuidance} loading={guidanceBusy} error={guidanceError} onRefresh={()=>refreshDocumentGuidance()}/>
          {draftMissing.length > 0 && <p className="review-alert"><ShieldAlert size={16}/> Complete {draftMissing.map(key => fieldConfig.find(([k]) => k === key)?.[1]).join(', ')} before generating. If a date is genuinely unknown, write “Not known” rather than guessing.</p>}
          <label className="review-confirm"><input type="checkbox" checked={draftConfirmed} onChange={e => setDraftConfirmed(e.target.checked)}/> <span>I have reviewed the narrative and confirmed the details I supplied. I understand this is a preliminary draft, not an official filing, and must be checked before use.</span></label>
          {draftPreview && <section className="draft-preview-panel" aria-label="Generated draft preview">
            <div><strong>Generated {documentTypes.find(d=>d.value===documentType)?.label || 'document'} — editable text preview</strong><small>Edit this draft before exporting. After editing, review and confirm it again; user-edited text is not legally validated.</small></div>
            <textarea className="draft-preview-editor" aria-label="Editable generated draft text" rows={13} maxLength={11000} value={draftPreview} onChange={e=>{setDraftPreview(e.target.value);setDraftPreviewEdited(true);setDraftConfirmed(false);}}/>
          </section>}
          {reviewError && <p className="review-alert" role="alert">{reviewError}</p>}
        </div>
        <div className="review-actions">
          <button type="button" className="review-cancel" onClick={() => setReviewOpen(false)} disabled={downloading}>Cancel</button>
          <button type="button" className="review-preview" onClick={previewDraft} disabled={previewBusy || downloading || !draftConfirmed || draftMissing.length > 0 || !draftFacts.trim()}>{previewBusy ? <LoaderCircle size={16} className="spin"/> : <FileText size={16}/>} Generate text preview</button>
          <button type="button" className="review-download" onClick={downloadDraft} disabled={downloading || previewBusy || !draftConfirmed || draftMissing.length > 0 || !draftFacts.trim() || !draftPreview.trim()}>{downloading ? <LoaderCircle size={16} className="spin"/> : <Download size={16}/>} Download {documentTypes.find(d=>d.value===documentType)?.label || 'draft'} PDF</button>
        </div>
      </section>
    </div>}
  </div>;
}
