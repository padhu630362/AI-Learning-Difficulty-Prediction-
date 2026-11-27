import React, { useState, useEffect, useRef, useCallback } from 'react';
import axiosClient from '../api/axiosClient';
import { useAuth } from '../context/AuthContext';
import { useSocket } from '../context/SocketContext';
import { useToast } from '../context/ToastContext';
import {
  MessageSquare,
  Send,
  Plus,
  Search,
  Check,
  CheckCheck,
  User,
  Shield,
  BookOpen,
  GraduationCap,
  Clock,
  Paperclip,
  Image as ImageIcon,
  FileText,
  File,
  Download,
  ExternalLink,
  Smile,
  MoreVertical,
  Reply,
  Forward,
  Edit3,
  Trash2,
  Copy,
  X,
  Info,
  Maximize2,
  RotateCcw,
  Users,
  CheckCircle2,
  AlertCircle,
  ArrowLeft,
  Camera,
  FolderOpen
} from 'lucide-react';

const QUICK_EMOJIS = ['\u{1F44D}', '\u{2764}\u{FE0F}', '\u{1F602}', '\u{1F62E}', '\u{1F622}', '\u{1F64F}', '\u{1F389}', '\u{1F525}'];
const MAX_UPLOAD_BYTES = 100 * 1024 * 1024; // 100 MB configurable limit

/**
 * Generate authenticated media URL attaching current session token.
 * Enables browser <img>, <video>, and <a> tags to load protected attachments.
 */
export const getAuthMediaUrl = (url, isDownload = false) => {
  if (!url) return '';
  const token =
    sessionStorage.getItem('token') ||
    localStorage.getItem('token') ||
    sessionStorage.getItem('edupredict_token') ||
    localStorage.getItem('edupredict_token');
  const separator = url.includes('?') ? '&' : '?';
  let fullUrl = url;
  if (token) {
    fullUrl += `${separator}token=${encodeURIComponent(token)}`;
  }
  if (isDownload) {
    fullUrl += `${fullUrl.includes('?') ? '&' : '?'}download=1`;
  }
  return fullUrl;
};

/**
 * Ultra-robust image attachment component:
 * 1. Fetches via authenticated fetch with Bearer token & creates local blob URL.
 * 2. Falls back to direct authenticated query-param URL.
 * 3. Shows sleek loading shimmer and clean retry/download card on error.
 */
const ChatImageAttachment = ({ att: rawAtt, onImageClick }) => {
  const att = rawAtt?.attachment ? { ...rawAtt.attachment, ...rawAtt } : (rawAtt || {});
  const [blobSrc, setBlobSrc] = useState(null);
  const [loaded, setLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  const rawUrl = att.url || (att.stored_name ? `/api/chat/attachments/${att.stored_name}` : '');
  const fileName = att.file_name || 'Attached Image';

  useEffect(() => {
    let active = true;
    setHasError(false);
    setLoaded(false);

    if (!rawUrl) {
      setHasError(true);
      return;
    }

    const token =
      sessionStorage.getItem('token') ||
      localStorage.getItem('token') ||
      sessionStorage.getItem('edupredict_token') ||
      localStorage.getItem('edupredict_token');

    const authUrl = getAuthMediaUrl(rawUrl);
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 7000);

    fetch(authUrl, { headers, signal: controller.signal })
      .then((res) => {
        clearTimeout(timeoutId);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.blob();
      })
      .then((blob) => {
        if (active) {
          const objUrl = URL.createObjectURL(blob);
          setBlobSrc(objUrl);
          setLoaded(true);
          setHasError(false);
        }
      })
      .catch(() => {
        clearTimeout(timeoutId);
        if (active) {
          // Direct authenticated query URL fallback
          setBlobSrc(authUrl);
        }
      });

    return () => {
      active = false;
      clearTimeout(timeoutId);
      controller.abort();
      if (blobSrc && blobSrc.startsWith('blob:')) {
        URL.revokeObjectURL(blobSrc);
      }
    };
  }, [rawUrl, retryKey]);

  return (
    <div className="rounded-2xl overflow-hidden relative group/img max-h-72 max-w-sm border border-black/10 dark:border-white/10 bg-forest-950/20 my-1.5 shadow-sm">
      {!loaded && !hasError && (
        <div className="w-full h-44 flex flex-col items-center justify-center bg-forest-100/50 dark:bg-forest-900/50 text-forest-500">
          <div className="w-7 h-7 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mb-2" />
          <span className="text-xs font-medium">Loading image...</span>
        </div>
      )}

      {hasError ? (
        <div className="p-3.5 text-center bg-forest-900/40 text-forest-200 text-xs flex flex-col items-center justify-center">
          <ImageIcon className="w-6 h-6 text-emerald-400 mb-1 opacity-80" />
          <p className="font-semibold text-xs text-white truncate max-w-[220px]">{fileName}</p>
          <div className="flex items-center gap-2 mt-2.5">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setHasError(false);
                setRetryKey((prev) => prev + 1);
              }}
              className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-[11px] transition-colors inline-flex items-center gap-1 shadow-xs"
            >
              <RotateCcw className="w-3 h-3" /> Retry Image
            </button>
            <a
              href={getAuthMediaUrl(rawUrl, true)}
              download={fileName}
              onClick={(e) => e.stopPropagation()}
              className="px-2.5 py-1 rounded-lg bg-white/20 hover:bg-white/30 text-white font-semibold text-[11px] transition-colors inline-flex items-center gap-1"
            >
              <Download className="w-3 h-3" /> Download
            </a>
          </div>
        </div>
      ) : (
        <div
          className="relative cursor-pointer"
          onClick={() => onImageClick && onImageClick({ ...att, previewUrl: blobSrc || getAuthMediaUrl(rawUrl), file_name: fileName })}
        >
          {blobSrc && (
            <img
              src={blobSrc}
              alt={fileName}
              loading="lazy"
              onLoad={() => {
                setLoaded(true);
                setHasError(false);
              }}
              onError={() => {
                const directUrl = getAuthMediaUrl(rawUrl);
                if (blobSrc.startsWith('blob:') && directUrl !== blobSrc) {
                  setBlobSrc(directUrl);
                } else {
                  setHasError(true);
                }
              }}
              className={`w-full max-h-72 object-cover transition-transform duration-300 group-hover/img:scale-[1.02] ${
                loaded ? 'opacity-100' : 'opacity-0 absolute inset-0'
              }`}
            />
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover/img:opacity-100 transition-opacity flex items-end justify-between p-2.5 text-white">
            <span className="text-[11px] font-medium bg-black/60 backdrop-blur-xs px-2 py-0.5 rounded-full truncate max-w-[200px]">
              {fileName}
            </span>
            <div className="flex items-center gap-1.5">
              <span className="p-1.5 rounded-lg bg-black/60 hover:bg-black/80 text-white transition-colors">
                <Maximize2 className="w-3.5 h-3.5" />
              </span>
              <a
                href={getAuthMediaUrl(rawUrl, true)}
                download={fileName}
                onClick={(e) => e.stopPropagation()}
                className="p-1.5 rounded-lg bg-black/60 hover:bg-black/80 text-white transition-colors"
                title="Download"
              >
                <Download className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

/**
 * In-App Camera Capture Modal
 * Supports live camera stream, circular shutter, preview & retake, and graceful mobile fallback.
 */
const CameraCaptureModal = ({ isOpen, onClose, onPhotoCaptured }) => {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [capturedBlob, setCapturedBlob] = useState(null);
  const [previewSrc, setPreviewSrc] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [facingMode, setFacingMode] = useState('user');
  const fallbackInputRef = useRef(null);

  const stopTracks = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  const startCamera = async (mode = 'user') => {
    setErrorMsg(null);
    setCapturedBlob(null);
    if (previewSrc) {
      URL.revokeObjectURL(previewSrc);
      setPreviewSrc(null);
    }
    stopTracks();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setErrorMsg('Camera access is not supported by your browser. You can select a photo from your files.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: mode,
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err) {
      console.warn('Camera access denied or unavailable', err);
      setErrorMsg('Camera permission was denied or camera device is unavailable. You can allow camera access or choose a photo from your files.');
    }
  };

  useEffect(() => {
    if (isOpen) {
      startCamera(facingMode);
    } else {
      stopTracks();
      if (previewSrc) {
        URL.revokeObjectURL(previewSrc);
        setPreviewSrc(null);
      }
      setCapturedBlob(null);
      setErrorMsg(null);
    }
    return () => {
      stopTracks();
      if (previewSrc) {
        URL.revokeObjectURL(previewSrc);
      }
    };
  }, [isOpen]);

  const handleCapture = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        setCapturedBlob(blob);
        const objUrl = URL.createObjectURL(blob);
        setPreviewSrc(objUrl);
        stopTracks();
      },
      'image/jpeg',
      0.92
    );
  };

  const handleRetake = () => {
    startCamera(facingMode);
  };

  const handleConfirmPhoto = () => {
    if (!capturedBlob) return;
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const file = new window.File(
      [capturedBlob],
      `camera_${timestamp}.jpg`,
      { type: 'image/jpeg' }
    );
    onPhotoCaptured(file);
    onClose();
  };

  const handleToggleFlip = () => {
    const nextMode = facingMode === 'user' ? 'environment' : 'user';
    setFacingMode(nextMode);
    startCamera(nextMode);
  };

  const handleFallbackFile = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      onPhotoCaptured(file);
      onClose();
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-white dark:bg-forest-950 rounded-3xl shadow-2xl border border-ivory-200 dark:border-forest-800 w-full max-w-lg overflow-hidden flex flex-col">
        {/* Modal Header */}
        <div className="p-4 border-b border-ivory-200 dark:border-forest-800 flex items-center justify-between bg-ivory-50/50 dark:bg-forest-900/40">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-700 dark:text-gold-400 flex items-center justify-center">
              <Camera className="w-4 h-4" />
            </div>
            <h3 className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
              Camera Snapshot
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-xl text-forest-400 hover:text-forest-600 hover:bg-ivory-100 dark:hover:bg-forest-900 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Viewfinder / Preview */}
        <div className="p-4 bg-black/90 flex flex-col items-center justify-center relative min-h-[300px] sm:min-h-[360px]">
          {errorMsg ? (
            <div className="p-6 text-center max-w-xs space-y-3">
              <AlertCircle className="w-10 h-10 text-amber-400 mx-auto" />
              <p className="text-xs text-white/90 leading-relaxed">{errorMsg}</p>
              <div className="pt-2 flex flex-col gap-2">
                <button
                  type="button"
                  onClick={() => fallbackInputRef.current?.click()}
                  className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs transition-colors"
                >
                  Choose Photo from Device
                </button>
                <input
                  type="file"
                  ref={fallbackInputRef}
                  onChange={handleFallbackFile}
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => startCamera(facingMode)}
                  className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-medium"
                >
                  Try Again
                </button>
              </div>
            </div>
          ) : previewSrc ? (
            <div className="relative w-full h-full flex items-center justify-center">
              <img
                src={previewSrc}
                alt="Captured snapshot"
                className="max-h-[340px] w-auto rounded-2xl object-contain border border-white/20 shadow-lg"
              />
            </div>
          ) : (
            <div className="relative w-full h-full flex items-center justify-center overflow-hidden rounded-2xl">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="w-full h-[320px] sm:h-[360px] object-cover rounded-2xl bg-black"
              />
              {/* Flip camera button */}
              <button
                type="button"
                onClick={handleToggleFlip}
                className="absolute top-3 right-3 p-2 rounded-full bg-black/60 hover:bg-black/80 text-white transition-colors backdrop-blur-xs"
                title="Switch front / rear camera"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>

        {/* Modal Footer Controls */}
        <div className="p-4 border-t border-ivory-200 dark:border-forest-800 flex items-center justify-between gap-3 bg-white dark:bg-forest-950">
          {previewSrc ? (
            <>
              <button
                type="button"
                onClick={handleRetake}
                className="px-4 py-2 rounded-xl bg-forest-100 hover:bg-forest-200 dark:bg-forest-900 dark:hover:bg-forest-850 text-forest-800 dark:text-forest-200 text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Retake
              </button>
              <button
                type="button"
                onClick={handleConfirmPhoto}
                className="px-5 py-2 rounded-xl bg-gradient-to-r from-emerald-600 to-forest-800 hover:from-emerald-700 hover:to-forest-900 text-white text-xs font-bold shadow-md inline-flex items-center gap-1.5 transition-all"
              >
                <Check className="w-4 h-4" /> Attach Photo
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl text-forest-500 hover:text-forest-700 text-xs font-semibold"
              >
                Cancel
              </button>
              {!errorMsg && (
                <button
                  type="button"
                  onClick={handleCapture}
                  className="px-6 py-2.5 rounded-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs shadow-lg inline-flex items-center gap-2 transition-transform active:scale-95"
                >
                  <span className="w-3 h-3 rounded-full bg-white animate-pulse" />
                  Capture Photo
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

const Chat = () => {
  const { user } = useAuth();
  const { socket, isConnected } = useSocket();
  const toast = useToast();

  // Sidebar navigation: 'chats' | 'users'
  const [sidebarMode, setSidebarMode] = useState('chats');

  // Conversations state
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [loadingConversations, setLoadingConversations] = useState(true);
  const [conversationSearch, setConversationSearch] = useState('');
  const [activeFilterTab, setActiveFilterTab] = useState('all'); // 'all' | 'unread' | 'groups'

  // Available Users / Contacts state
  const [contacts, setContacts] = useState([]);
  const [loadingContacts, setLoadingContacts] = useState(false);
  const [userSearch, setUserSearch] = useState('');
  const [userRoleFilter, setUserRoleFilter] = useState('all'); // 'all' | 'instructor' | 'admin' | 'student'

  // Messages state
  const [messages, setMessages] = useState([]);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [newMessage, setNewMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [chatSearchTerm, setChatSearchTerm] = useState('');
  const [isChatSearchOpen, setIsChatSearchOpen] = useState(false);

  // Message interactive actions
  const [replyingTo, setReplyingTo] = useState(null);
  const [editingMessage, setEditingMessage] = useState(null);
  const [editContent, setEditContent] = useState('');
  const [messageActionMenuId, setMessageActionMenuId] = useState(null);

  // Modals state
  const [messageToDelete, setMessageToDelete] = useState(null);
  const [messageToForward, setMessageToForward] = useState(null);
  const [forwardDestinationType, setForwardDestinationType] = useState('conversation'); // 'conversation' | 'contact'
  const [forwardTargetId, setForwardTargetId] = useState('');
  const [forwardSearch, setForwardSearch] = useState('');
  const [forwarding, setForwarding] = useState(false);
  const [lightboxAttachment, setLightboxAttachment] = useState(null);

  // Group creation modal state
  const [isGroupModalOpen, setIsGroupModalOpen] = useState(false);
  const [groupTitle, setGroupTitle] = useState('');
  const [selectedParticipants, setSelectedParticipants] = useState([]);
  const [groupSearch, setGroupSearch] = useState('');
  const [creatingGroup, setCreatingGroup] = useState(false);

  // Attachments state
  const [pendingAttachments, setPendingAttachments] = useState([]);
  const [uploadingAttachment, setUploadingAttachment] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isAttachmentMenuOpen, setIsAttachmentMenuOpen] = useState(false);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const photoInputRef = useRef(null);
  const docInputRef = useRef(null);
  const attachmentMenuRef = useRef(null);

  // Details Drawer (WhatsApp Style)
  const [isDetailsOpen, setIsDetailsOpen] = useState(false);
  const [detailsTab, setDetailsTab] = useState('media'); // 'media' | 'docs' | 'links'
  const [mediaData, setMediaData] = useState({ media: [], documents: [], links: [] });
  const [loadingMedia, setLoadingMedia] = useState(false);

  // Online Presence & Typing State
  const [onlineUserIds, setOnlineUserIds] = useState(new Set());
  const [otherTyping, setOtherTyping] = useState(null);
  const typingTimeoutRef = useRef(null);

  // Scroll references
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);

  const scrollToBottom = (behavior = 'smooth') => {
    messagesEndRef.current?.scrollIntoView({ behavior });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, otherTyping]);

  // Load conversations
  const fetchConversations = useCallback(async () => {
    try {
      const res = await axiosClient.get('/chat/conversations');
      setConversations(res.data.conversations || []);
    } catch (err) {
      console.error('Failed to load conversations', err);
    } finally {
      setLoadingConversations(false);
    }
  }, []);

  // Load available users / contacts from actual DB
  const fetchContacts = useCallback(async () => {
    setLoadingContacts(true);
    try {
      const res = await axiosClient.get('/chat/contacts');
      const raw = res.data.contacts || [];
      const deduped = [...new Map(raw.map((c) => [c.id, c])).values()];
      setContacts(deduped);
    } catch (err) {
      console.error('Failed to load contacts', err);
    } finally {
      setLoadingContacts(false);
    }
  }, []);

  // Fetch online users from backend
  const fetchOnlineUsers = useCallback(async () => {
    try {
      const res = await axiosClient.get('/chat/online-users');
      setOnlineUserIds(new Set(res.data.online_users || []));
    } catch (err) {
      console.error('Failed to load online users', err);
    }
  }, []);

  useEffect(() => {
    fetchConversations();
    fetchContacts();
    fetchOnlineUsers();
  }, [fetchConversations, fetchContacts, fetchOnlineUsers]);

  // Load messages for active conversation
  const fetchMessages = useCallback(async (convId, search = '') => {
    if (!convId) return;
    setLoadingMessages(true);
    try {
      const params = search ? { search } : {};
      const res = await axiosClient.get(`/chat/conversations/${convId}/messages`, { params });
      setMessages(res.data.messages || []);
      // Reset unread counter on active conversation
      setConversations((prev) =>
        prev.map((c) => (c.id === convId ? { ...c, unread_count: 0 } : c))
      );
    } catch (err) {
      console.error('Failed to load messages', err);
      toast.error('Failed to load message history.');
    } finally {
      setLoadingMessages(false);
    }
  }, [toast]);

  // Load shared media / documents / links
  const fetchSharedMedia = useCallback(async (convId) => {
    if (!convId) return;
    setLoadingMedia(true);
    try {
      const res = await axiosClient.get(`/chat/conversations/${convId}/media`);
      setMediaData(res.data);
    } catch (err) {
      console.error('Failed to load shared media', err);
    } finally {
      setLoadingMedia(false);
    }
  }, []);

  useEffect(() => {
    if (activeConversation) {
      fetchMessages(activeConversation.id, chatSearchTerm);
      if (isDetailsOpen) {
        fetchSharedMedia(activeConversation.id);
      }
    }
  }, [activeConversation, chatSearchTerm, isDetailsOpen, fetchMessages, fetchSharedMedia]);

  // Close attachment menu on outside click or Escape
  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (attachmentMenuRef.current && !attachmentMenuRef.current.contains(e.target)) {
        setIsAttachmentMenuOpen(false);
      }
    };
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setIsAttachmentMenuOpen(false);
      }
    };
    if (isAttachmentMenuOpen) {
      document.addEventListener('mousedown', handleOutsideClick);
      document.addEventListener('touchstart', handleOutsideClick);
      document.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
      document.removeEventListener('touchstart', handleOutsideClick);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isAttachmentMenuOpen]);

  // Socket.IO event registrations
  useEffect(() => {
    if (!socket) return;

    // Join user personal notification room
    if (user?.id) {
      socket.emit('join_user_room', { user_id: user.id });
    }

    // Join conversation room if active
    if (activeConversation?.id) {
      socket.emit('join_conversation', { conversation_id: activeConversation.id });
    }

    // Handle new incoming message
    const handleNewMessage = (msg) => {
      if (activeConversation && msg.conversation_id === activeConversation.id) {
        setMessages((prev) => {
          if (prev.some((m) => m.id === msg.id)) return prev;
          return [...prev, msg];
        });
        socket.emit('mark_read', { conversation_id: activeConversation.id });
      }

      // Update sidebar conversation item
      setConversations((prev) =>
        prev.map((c) => {
          if (c.id === msg.conversation_id) {
            const isCurrent = activeConversation?.id === msg.conversation_id;
            return {
              ...c,
              last_message: msg,
              updated_at: msg.created_at,
              unread_count: isCurrent || msg.sender_id === user?.id ? 0 : (c.unread_count || 0) + 1
            };
          }
          return c;
        }).sort((a, b) => new Date(b.updated_at || 0) - new Date(a.updated_at || 0))
      );
    };

    // Handle message edited
    const handleMessageEdited = (data) => {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === data.message_id
            ? { ...m, content: data.content, is_edited: true, edited_at: data.edited_at }
            : m
        )
      );
    };

    // Handle reaction updated
    const handleReactionUpdated = (data) => {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === data.message_id ? { ...m, reactions: data.reactions } : m
        )
      );
    };

    // Handle message deleted for everyone
    const handleDeletedEveryone = (data) => {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === data.message_id
            ? {
                ...m,
                content: 'This message was deleted',
                is_deleted_everyone: true,
                attachments: [],
                reactions: [],
                links: []
              }
            : m
        )
      );
    };

    // Handle read receipts
    const handleMessagesRead = (data) => {
      if (activeConversation && data.conversation_id === activeConversation.id) {
        setMessages((prev) =>
          prev.map((m) =>
            m.sender_id === user?.id ? { ...m, is_read: true, status: 'read' } : m
          )
        );
      }
    };

    // Handle online/offline presence
    const handleUserStatusChanged = (data) => {
      setOnlineUserIds((prev) => {
        const next = new Set(prev);
        if (data.status === 'online') {
          next.add(data.user_id);
        } else {
          next.delete(data.user_id);
        }
        return next;
      });

      setContacts((prev) =>
        prev.map((c) =>
          c.id === data.user_id
            ? { ...c, is_online: data.status === 'online', last_seen: data.last_seen || c.last_seen }
            : c
        )
      );
    };

    // Handle typing indicators
    const handleUserTyping = (data) => {
      if (activeConversation && data.conversation_id === activeConversation.id) {
        if (data.user_id !== user?.id) {
          if (data.is_typing) {
            setOtherTyping(data.user_name || 'Someone');
          } else {
            setOtherTyping(null);
          }
        }
      }
    };

    // Handle conversation created (for groups)
    const handleConversationCreated = (data) => {
      if (data?.conversation) {
        setConversations((prev) => {
          if (prev.some((c) => c.id === data.conversation.id)) return prev;
          return [data.conversation, ...prev];
        });
      }
    };

    socket.on('new_message', handleNewMessage);
    socket.on('message_edited', handleMessageEdited);
    socket.on('message_reaction_updated', handleReactionUpdated);
    socket.on('message_deleted_everyone', handleDeletedEveryone);
    socket.on('messages_read', handleMessagesRead);
    socket.on('user_status_changed', handleUserStatusChanged);
    socket.on('user_typing', handleUserTyping);
    socket.on('conversation_created', handleConversationCreated);

    return () => {
      socket.off('new_message', handleNewMessage);
      socket.off('message_edited', handleMessageEdited);
      socket.off('message_reaction_updated', handleReactionUpdated);
      socket.off('message_deleted_everyone', handleDeletedEveryone);
      socket.off('messages_read', handleMessagesRead);
      socket.off('user_status_changed', handleUserStatusChanged);
      socket.off('user_typing', handleUserTyping);
      socket.off('conversation_created', handleConversationCreated);
      if (activeConversation?.id) {
        socket.emit('leave_conversation', { conversation_id: activeConversation.id });
      }
    };
  }, [socket, activeConversation, user]);

  // Handle typing trigger with debounce
  const emitTyping = (isTyping) => {
    if (!socket || !activeConversation) return;
    socket.emit('typing', {
      conversation_id: activeConversation.id,
      is_typing: isTyping,
      user_id: user?.id,
      user_name: user?.full_name || 'User'
    });
  };

  const handleInputChange = (e) => {
    setNewMessage(e.target.value);
    emitTyping(true);
    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);
    typingTimeoutRef.current = setTimeout(() => {
      emitTyping(false);
    }, 2000);
  };

  // Start or open conversation with an available user (prevents duplicates)
  const handleStartConversation = async (contact) => {
    // 1. Check if conversation already exists in state
    const existing = conversations.find(
      (c) => !c.is_group && (c.other_participant?.id === contact.id || c.participants?.some((p) => p.id === contact.id))
    );
    if (existing) {
      setActiveConversation(existing);
      setSidebarMode('chats');
      return;
    }

    // 2. Otherwise provision new conversation
    try {
      const res = await axiosClient.post('/chat/conversations', { recipient_id: contact.id });
      const newConv = res.data.conversation;
      setConversations((prev) => [newConv, ...prev.filter((c) => c.id !== newConv.id)]);
      setActiveConversation(newConv);
      setSidebarMode('chats');
      toast.success(`Chat started with ${contact.full_name}`);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to start conversation.');
    }
  };

  // Create Study Group
  const handleCreateGroup = async () => {
    if (!groupTitle.trim()) {
      toast.error('Please enter a group subject or name.');
      return;
    }
    if (selectedParticipants.length === 0) {
      toast.error('Please select at least one contact for the group.');
      return;
    }

    setCreatingGroup(true);
    try {
      const res = await axiosClient.post('/chat/conversations/group', {
        title: groupTitle.trim(),
        participant_ids: selectedParticipants,
        is_group: true
      });
      const newConv = res.data.conversation;
      setConversations((prev) => [newConv, ...prev.filter((c) => c.id !== newConv.id)]);
      setActiveConversation(newConv);
      setIsGroupModalOpen(false);
      setGroupTitle('');
      setSelectedParticipants([]);
      toast.success(`Group "${groupTitle}" created successfully!`);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to create group.');
    } finally {
      setCreatingGroup(false);
    }
  };

  // Send message
  const handleSendMessage = async (e) => {
    e?.preventDefault();
    if ((!newMessage.trim() && pendingAttachments.length === 0) || !activeConversation || sending) {
      return;
    }

    setSending(true);
    const payload = {
      content: newMessage.trim(),
      reply_to_id: replyingTo?.id || null,
      attachments: pendingAttachments
    };

    try {
      const res = await axiosClient.post(
        `/chat/conversations/${activeConversation.id}/messages`,
        payload
      );
      const sentMsg = res.data.message;

      // Optimistic update
      setMessages((prev) => [...prev, sentMsg]);
      setNewMessage('');
      setReplyingTo(null);
      setPendingAttachments([]);
      emitTyping(false);

      // Update active conversation in list
      setConversations((prev) =>
        prev.map((c) =>
          c.id === activeConversation.id
            ? { ...c, last_message: sentMsg, updated_at: sentMsg.created_at }
            : c
        ).sort((a, b) => new Date(b.updated_at || 0) - new Date(a.updated_at || 0))
      );
    } catch (err) {
      console.error('Failed to send message', err);
      toast.error(err.response?.data?.error || 'Failed to send message.');
    } finally {
      setSending(false);
    }
  };

  // Upload file attachments (supports multiple selection, photos, documents, and camera)
  const handleUploadFiles = async (filesOrEvent) => {
    let files = [];
    if (filesOrEvent?.target?.files) {
      files = Array.from(filesOrEvent.target.files);
    } else if (Array.isArray(filesOrEvent)) {
      files = filesOrEvent;
    } else if (filesOrEvent instanceof File) {
      files = [filesOrEvent];
    }
    if (!files || files.length === 0) return;

    // Allowed extensions check (matching backend)
    const allowedExts = [
      'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg',
      'pdf', 'docx', 'doc', 'txt', 'csv', 'xlsx', 'pptx', 'zip',
      'mp3', 'wav', 'mp4'
    ];

    const validFiles = [];
    for (const file of files) {
      const ext = file.name.split('.').pop()?.toLowerCase();
      if (!ext || !allowedExts.includes(ext)) {
        toast.error(`"${file.name}" has an unsupported format.`);
        continue;
      }
      if (file.size > MAX_UPLOAD_BYTES) {
        toast.error(
          `"${file.name}" (${(file.size / (1024 * 1024)).toFixed(1)} MB) exceeds 100MB limit.`
        );
        continue;
      }
      validFiles.push(file);
    }

    if (validFiles.length === 0) return;

    setUploadingAttachment(true);
    setUploadProgress(0);

    let successCount = 0;
    for (let i = 0; i < validFiles.length; i++) {
      const file = validFiles[i];
      const formData = new FormData();
      formData.append('file', file);

      try {
        const res = await axiosClient.post('/chat/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            if (progressEvent.total) {
              const filePercent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
              const overallPercent = Math.round(((i * 100) + filePercent) / validFiles.length);
              setUploadProgress(overallPercent);
            }
          }
        });

        const attachment = res.data.attachment || res.data;
        if (attachment.category === 'image' || file.type.startsWith('image/')) {
          attachment.localPreviewUrl = URL.createObjectURL(file);
        }
        setPendingAttachments((prev) => [...prev, attachment]);
        successCount++;
      } catch (err) {
        console.error('Upload failed for', file.name, err);
        toast.error(err.response?.data?.error || `Failed to upload "${file.name}".`);
      }
    }

    setUploadingAttachment(false);
    setUploadProgress(0);
    if (successCount > 0) {
      toast.success(
        successCount === 1
          ? `${validFiles[0].name} ready to send.`
          : `${successCount} attachments ready to send.`
      );
    }
  };

  // Handle Edit Message
  const handleSaveEdit = async () => {
    if (!editingMessage || !editContent.trim()) return;
    try {
      const res = await axiosClient.put(`/chat/messages/${editingMessage.id}`, {
        content: editContent.trim()
      });
      setMessages((prev) =>
        prev.map((m) => (m.id === editingMessage.id ? res.data.message : m))
      );
      setEditingMessage(null);
      setEditContent('');
      toast.success('Message updated.');
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to edit message.');
    }
  };

  // Handle Emoji Reaction
  const handleToggleReaction = async (msgId, emoji) => {
    try {
      const res = await axiosClient.post(`/chat/messages/${msgId}/react`, { emoji });
      setMessages((prev) =>
        prev.map((m) => (m.id === msgId ? { ...m, reactions: res.data.reactions } : m))
      );
      setMessageActionMenuId(null);
    } catch (err) {
      toast.error('Failed to react to message.');
    }
  };

  // Confirm delete message
  const handleConfirmDelete = async (deleteFor) => {
    if (!messageToDelete) return;
    try {
      await axiosClient.post(`/chat/messages/${messageToDelete.id}/delete`, {
        delete_for: deleteFor
      });

      if (deleteFor === 'me') {
        setMessages((prev) => prev.filter((m) => m.id !== messageToDelete.id));
      } else {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === messageToDelete.id
              ? {
                  ...m,
                  content: 'This message was deleted',
                  is_deleted_everyone: true,
                  attachments: [],
                  reactions: [],
                  links: []
                }
              : m
          )
        );
      }
      toast.success(deleteFor === 'everyone' ? 'Message deleted for everyone.' : 'Message deleted for you.');
      setMessageToDelete(null);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete message.');
    }
  };

  // Forward message modal trigger
  const handleOpenForwardModal = (msg) => {
    setMessageToForward(msg);
    setForwardTargetId('');
    setForwardSearch('');
    setForwardDestinationType('conversation');
    setMessageActionMenuId(null);
  };

  // Confirm forward message
  const handleConfirmForward = async () => {
    if (!messageToForward || !forwardTargetId) return;
    setForwarding(true);
    try {
      const payload = {
        message_id: messageToForward.id
      };
      if (forwardDestinationType === 'conversation') {
        payload.target_conversation_id = parseInt(forwardTargetId, 10);
      } else {
        payload.target_recipient_id = parseInt(forwardTargetId, 10);
      }

      await axiosClient.post('/chat/messages/forward', payload);
      toast.success('Message forwarded successfully.');
      setMessageToForward(null);
      setForwardTargetId('');
      await fetchConversations();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to forward message.');
    } finally {
      setForwarding(false);
    }
  };

  // Delete conversation from sidebar
  const handleDeleteConversation = async (e, convId) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to remove this conversation from your list?')) return;
    try {
      await axiosClient.delete(`/chat/conversations/${convId}`);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (activeConversation?.id === convId) {
        setActiveConversation(null);
        setMessages([]);
      }
      toast.success('Conversation removed.');
    } catch (err) {
      toast.error('Failed to delete conversation.');
    }
  };

  // Copy message text
  const handleCopyText = (content) => {
    if (!content) return;
    navigator.clipboard.writeText(content);
    toast.success('Message copied to clipboard.');
    setMessageActionMenuId(null);
  };

  // Scroll to quoted reply in feed
  const scrollToQuotedMessage = (msgId) => {
    if (!msgId) return;
    const elem = document.getElementById(`msg-${msgId}`);
    if (elem) {
      elem.scrollIntoView({ behavior: 'smooth', block: 'center' });
      elem.classList.add('ring-2', 'ring-gold-500', 'bg-gold-500/10');
      setTimeout(() => {
        elem.classList.remove('ring-2', 'ring-gold-500', 'bg-gold-500/10');
      }, 2000);
    } else {
      toast.info('Referenced message is earlier in chat history.');
    }
  };

  // Role icon helper
  const getRoleIcon = (role) => {
    switch (role?.toLowerCase()) {
      case 'admin':
        return <Shield className="w-3.5 h-3.5 text-gold-500 shrink-0" />;
      case 'instructor':
        return <BookOpen className="w-3.5 h-3.5 text-emerald-500 shrink-0" />;
      default:
        return <GraduationCap className="w-3.5 h-3.5 text-forest-400 shrink-0" />;
    }
  };

  // Format timestamp helper
  const formatTime = (ts) => {
    if (!ts) return '';
    try {
      const d = new Date(ts);
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  };

  // Filter conversations: All | Unread | Groups
  const filteredConversations = conversations.filter((c) => {
    if (c.is_deleted) return false;
    if (activeFilterTab === 'unread' && (!c.unread_count || c.unread_count === 0)) return false;
    if (activeFilterTab === 'groups' && !c.is_group) return false;

    if (!conversationSearch.trim()) return true;
    const q = conversationSearch.toLowerCase();
    const otherName = (c.other_participant?.full_name || c.title || '').toLowerCase();
    const lastContent = (c.last_message?.content || '').toLowerCase();
    return otherName.includes(q) || lastContent.includes(q);
  });

  // Filter available users / contacts
  const filteredContacts = contacts.filter((c) => {
    // 1. Role-based communication permission enforcement:
    // Student: Can communicate ONLY with Instructors. Students must not see or message Admin users.
    if (user?.role === 'student' && c.role?.toLowerCase() !== 'instructor') {
      return false;
    }
    // Instructor: Can communicate with Students, Admins, and other Instructors
    if (user?.role === 'instructor' && !['student', 'admin', 'instructor'].includes(c.role?.toLowerCase())) {
      return false;
    }
    // Admin: Can communicate with Students and Instructors as usual
    if (user?.role === 'admin' && !['student', 'instructor', 'admin'].includes(c.role?.toLowerCase())) {
      return false;
    }

    if (userRoleFilter !== 'all' && c.role?.toLowerCase() !== userRoleFilter) {
      return false;
    }
    if (!userSearch.trim()) return true;
    const q = userSearch.toLowerCase();
    const name = (c.full_name || '').toLowerCase();
    const username = (c.username || '').toLowerCase();
    return name.includes(q) || username.includes(q);
  });

  const unreadTotal = conversations.reduce((acc, c) => acc + (c.unread_count || 0), 0);
  const isContactOnline = activeConversation && !activeConversation.is_group && activeConversation.other_participant
    ? onlineUserIds.has(activeConversation.other_participant.id)
    : false;

  return (
    <div className="h-full flex overflow-hidden bg-ivory-50 dark:bg-forest-980 relative">
      {/* ─────────────────────────────────────────────────────────────
          LEFT SIDEBAR: Dual-Mode (Chats vs Available Users)
          ───────────────────────────────────────────────────────────── */}
      <div
        className={`${
          activeConversation ? 'hidden md:flex' : 'flex'
        } w-full md:w-80 lg:w-96 flex-col border-r border-ivory-200 dark:border-forest-800 bg-white dark:bg-forest-950 shrink-0 h-full`}
      >
        {/* Header with Title and Mode Switcher */}
        <div className="p-3.5 border-b border-ivory-200 dark:border-forest-800 space-y-3 bg-ivory-50/50 dark:bg-forest-900/40">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-emerald-600 to-forest-800 flex items-center justify-center text-white shadow-xs">
                <MessageSquare className="w-4 h-4 text-gold-300" />
              </div>
              <h1 className="font-serif font-bold text-base text-forest-950 dark:text-forest-100">
                EduPredict Chat
              </h1>
            </div>

            <div className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 font-semibold bg-emerald-50 dark:bg-emerald-950/60 px-2.5 py-1 rounded-full border border-emerald-500/20">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span>Online</span>
            </div>
          </div>

          {/* Segmented Dual Switcher */}
          <div className="grid grid-cols-2 p-1 rounded-xl bg-ivory-200/80 dark:bg-forest-900/90 text-xs font-semibold">
            <button
              onClick={() => setSidebarMode('chats')}
              className={`py-2 rounded-lg flex items-center justify-center gap-2 transition-all ${
                sidebarMode === 'chats'
                  ? 'bg-white dark:bg-forest-800 text-forest-950 dark:text-forest-100 shadow-xs font-bold'
                  : 'text-forest-600 dark:text-forest-400 hover:text-forest-950 dark:hover:text-forest-200'
              }`}
            >
              <MessageSquare className="w-3.5 h-3.5 text-emerald-600 dark:text-gold-400" />
              <span>Chats</span>
            </button>
            <button
              onClick={() => {
                setSidebarMode('users');
                fetchContacts();
              }}
              className={`py-2 rounded-lg flex items-center justify-center gap-2 transition-all ${
                sidebarMode === 'users'
                  ? 'bg-white dark:bg-forest-800 text-forest-950 dark:text-forest-100 shadow-xs font-bold'
                  : 'text-forest-600 dark:text-forest-400 hover:text-forest-950 dark:hover:text-forest-200'
              }`}
            >
              <Users className="w-3.5 h-3.5 text-emerald-600 dark:text-gold-400" />
              <span>Available Users</span>
            </button>
          </div>
        </div>

        {/* ─────────────────────────────────────────────────────────────
            MODE A: CONVERSATIONS LIST
            ───────────────────────────────────────────────────────────── */}
        {sidebarMode === 'chats' && (
          <div className="flex-1 flex flex-col min-h-0">
            {/* Search Input */}
            <div className="p-2.5 border-b border-ivory-100 dark:border-forest-850">
              <div className="relative">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-forest-400" />
                <input
                  type="text"
                  placeholder="Search chats by name or message..."
                  value={conversationSearch}
                  onChange={(e) => setConversationSearch(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl text-xs bg-ivory-100/70 dark:bg-forest-900/60 border border-ivory-200 dark:border-forest-800 text-forest-950 dark:text-forest-100 placeholder-forest-400 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
                {conversationSearch && (
                  <button
                    onClick={() => setConversationSearch('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-forest-400 hover:text-forest-600"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>

            {/* Conversation Filter Tabs: All, Unread, Groups + New Group Action */}
            <div className="flex items-center justify-between px-3 py-2 border-b border-ivory-200 dark:border-forest-800 bg-ivory-50/50 dark:bg-forest-950/50">
              <div className="flex items-center gap-1">
                {[
                  { id: 'all', label: 'All' },
                  { id: 'unread', label: 'Unread' },
                  { id: 'groups', label: 'Groups', icon: Users }
                ].map((tab) => {
                  const TabIcon = tab.icon;
                  const isActive = activeFilterTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveFilterTab(tab.id)}
                      className={`px-3 py-1 rounded-xl text-xs font-semibold transition-all inline-flex items-center gap-1.5 ${
                        isActive
                          ? 'bg-emerald-600 dark:bg-gold-500 text-white dark:text-forest-950 shadow-xs'
                          : 'text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900'
                      }`}
                    >
                      {TabIcon && <TabIcon className="w-3.5 h-3.5" />}
                      <span>{tab.label}</span>
                    </button>
                  );
                })}
              </div>

              {/* Create Group Button */}
              <button
                onClick={() => setIsGroupModalOpen(true)}
                className="px-2.5 py-1 rounded-xl bg-forest-100 hover:bg-forest-200 dark:bg-forest-900 dark:hover:bg-forest-850 text-emerald-700 dark:text-gold-400 font-bold text-xs transition-colors inline-flex items-center gap-1 border border-forest-200 dark:border-forest-800 shadow-2xs"
                title="Create New Study Group"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Group</span>
              </button>
            </div>

            {/* Conversation List */}
            <div className="flex-1 overflow-y-auto divide-y divide-ivory-100 dark:divide-forest-850">
              {loadingConversations ? (
                <div className="p-8 text-center text-xs text-forest-400">
                  <div className="w-6 h-6 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                  Loading conversations...
                </div>
              ) : filteredConversations.length === 0 ? (
                <div className="p-8 text-center text-xs text-forest-400 space-y-2">
                  <MessageSquare className="w-8 h-8 text-forest-300 dark:text-forest-700 mx-auto" />
                  <p className="font-semibold text-forest-600 dark:text-forest-300">
                    {activeFilterTab === 'groups'
                      ? 'No groups yet'
                      : activeFilterTab === 'unread'
                      ? 'No unread messages'
                      : 'No active conversations'}
                  </p>
                  <p className="text-[11px]">
                    {activeFilterTab === 'groups' ? (
                      <button
                        onClick={() => setIsGroupModalOpen(true)}
                        className="text-emerald-600 dark:text-gold-400 font-bold hover:underline"
                      >
                        Create your first study group &rarr;
                      </button>
                    ) : (
                      'Switch to "Available Users" to start a chat.'
                    )}
                  </p>
                </div>
              ) : (
                filteredConversations.map((conv) => {
                  const isSelected = activeConversation?.id === conv.id;
                  const isOnline = conv.other_participant
                    ? onlineUserIds.has(conv.other_participant.id)
                    : false;

                  return (
                    <div
                      key={conv.id}
                      onClick={() => {
                        setActiveConversation(conv);
                        setIsDetailsOpen(false);
                      }}
                      className={`p-3 cursor-pointer transition-colors relative flex items-center gap-3 group ${
                        isSelected
                          ? 'bg-emerald-50 dark:bg-emerald-950/30 border-l-4 border-emerald-600 dark:border-gold-500'
                          : 'hover:bg-ivory-50 dark:hover:bg-forest-900/60'
                      }`}
                    >
                      {/* Avatar */}
                      {conv.is_group ? (
                        <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-emerald-600 to-forest-800 flex items-center justify-center text-white shadow-xs shrink-0 font-bold border border-gold-500/30">
                          <Users className="w-5 h-5" />
                        </div>
                      ) : (
                        <div className="relative shrink-0">
                          <div className="w-11 h-11 rounded-2xl bg-forest-200 dark:bg-forest-800 flex items-center justify-center font-bold text-forest-800 dark:text-forest-200 uppercase text-sm shadow-xs">
                            {conv.other_participant?.full_name?.charAt(0) || 'U'}
                          </div>
                          {isOnline && (
                            <span className="absolute -bottom-0.5 -right-0.5 w-3.5 h-3.5 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-forest-950" />
                          )}
                        </div>
                      )}

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-1 mb-0.5">
                          <div className="flex items-center gap-1.5 truncate">
                            <span className="font-bold text-xs sm:text-sm text-forest-950 dark:text-forest-100 truncate">
                              {conv.is_group
                                ? conv.title
                                : conv.other_participant?.full_name || 'Conversation'}
                            </span>
                            {!conv.is_group && conv.other_participant?.role && (
                              <span className="shrink-0">{getRoleIcon(conv.other_participant.role)}</span>
                            )}
                            {conv.is_group && (
                              <span className="text-[9px] px-1.5 py-0.2 rounded font-bold uppercase bg-gold-500/15 text-gold-700 dark:text-gold-300 border border-gold-500/30">
                                Group
                              </span>
                            )}
                          </div>
                          <span className="text-[10px] text-forest-400 shrink-0">
                            {formatTime(conv.last_message?.created_at || conv.updated_at)}
                          </span>
                        </div>

                        <div className="flex items-center justify-between gap-2">
                          <p className="text-xs text-forest-500 dark:text-forest-400 truncate">
                            {conv.last_message ? (
                              <span>
                                {conv.is_group && conv.last_message.sender_name && (
                                  <span className="font-semibold text-forest-700 dark:text-forest-300">
                                    {conv.last_message.sender_id === user?.id
                                      ? 'You: '
                                      : `${conv.last_message.sender_name.split(' ')[0]}: `}
                                  </span>
                                )}
                                {conv.last_message.content ||
                                  (conv.last_message.attachments?.length
                                    ? '📎 Attachment'
                                    : 'Message')}
                              </span>
                            ) : (
                              <span className="italic text-forest-400">
                                {conv.is_group
                                  ? `${conv.participants?.length || 2} members`
                                  : 'No messages yet'}
                              </span>
                            )}
                          </p>

                          {/* Unread Badge */}
                          {conv.unread_count > 0 && (
                            <span className="w-5 h-5 rounded-full bg-gold-500 text-forest-950 font-bold text-[10px] flex items-center justify-center shrink-0">
                              {conv.unread_count}
                            </span>
                          )}
                        </div>
                      </div>

                      {/* Delete action on hover */}
                      <button
                        onClick={(e) => handleDeleteConversation(e, conv.id)}
                        className="opacity-0 group-hover:opacity-100 p-1 text-forest-400 hover:text-rose-500 transition-opacity absolute right-2 bottom-2"
                        title="Delete conversation"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* ─────────────────────────────────────────────────────────────
            MODE B: AVAILABLE USERS DIRECTORY
            ───────────────────────────────────────────────────────────── */}
        {sidebarMode === 'users' && (
          <div className="flex-1 flex flex-col min-h-0">
            {/* Search Input */}
            <div className="p-2.5 border-b border-ivory-100 dark:border-forest-850">
              <div className="relative">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-forest-400" />
                <input
                  type="text"
                  placeholder="Search by name, role or username..."
                  value={userSearch}
                  onChange={(e) => setUserSearch(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl text-xs bg-ivory-100/70 dark:bg-forest-900/60 border border-ivory-200 dark:border-forest-800 text-forest-950 dark:text-forest-100 placeholder-forest-400 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
                {userSearch && (
                  <button
                    onClick={() => setUserSearch('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-forest-400 hover:text-forest-600"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>

            {/* Role Filter Chips */}
            <div className="flex items-center gap-1.5 px-3 py-2 border-b border-ivory-200 dark:border-forest-800 overflow-x-auto bg-ivory-50/50 dark:bg-forest-950/50">
              {(user?.role === 'student'
                ? [{ id: 'all', label: 'Instructors' }]
                : [
                    { id: 'all', label: 'All' },
                    { id: 'instructor', label: 'Instructors' },
                    { id: 'admin', label: 'Admins' },
                    { id: 'student', label: 'Students' }
                  ]
              ).map((rf) => (
                <button
                  key={rf.id}
                  onClick={() => setUserRoleFilter(rf.id)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                    userRoleFilter === rf.id
                      ? 'bg-forest-900 text-white dark:bg-gold-500 dark:text-forest-950 shadow-xs'
                      : 'text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900'
                  }`}
                >
                  {rf.label}
                </button>
              ))}
            </div>

            {/* Contact Cards List */}
            <div className="flex-1 overflow-y-auto divide-y divide-ivory-100 dark:divide-forest-850">
              {loadingContacts ? (
                <div className="p-8 text-center text-xs text-forest-400">
                  <div className="w-6 h-6 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                  Loading available users...
                </div>
              ) : filteredContacts.length === 0 ? (
                <div className="p-8 text-center text-xs text-forest-400">
                  No matching users found in the system.
                </div>
              ) : (
                filteredContacts.map((contact) => {
                  const isOnline = onlineUserIds.has(contact.id);
                  return (
                    <div
                      key={contact.id}
                      onClick={() => handleStartConversation(contact)}
                      className="p-3 hover:bg-ivory-50 dark:hover:bg-forest-900/60 cursor-pointer transition-colors flex items-center justify-between gap-3 group"
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="relative shrink-0">
                          <div className="w-10 h-10 rounded-2xl bg-forest-200 dark:bg-forest-800 flex items-center justify-center font-bold text-xs uppercase text-forest-800 dark:text-forest-200 shadow-xs">
                            {contact.full_name?.charAt(0) || 'U'}
                          </div>
                          {isOnline && (
                            <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-forest-950" />
                          )}
                        </div>

                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5">
                            <span className="font-bold text-xs sm:text-sm text-forest-950 dark:text-forest-100 truncate">
                              {contact.full_name}
                            </span>
                            {getRoleIcon(contact.role)}
                          </div>
                          <p className="text-[11px] text-forest-400 truncate">
                            {contact.username} &bull;{' '}
                            <span className="capitalize">{contact.role}</span>
                          </p>
                        </div>
                      </div>

                      <div className="text-right shrink-0">
                        {isOnline ? (
                          <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                            Online
                          </span>
                        ) : (
                          <span className="text-[10px] text-forest-400">Offline</span>
                        )}
                        <span className="text-[10px] text-emerald-600 dark:text-gold-400 font-bold block opacity-0 group-hover:opacity-100 transition-opacity">
                          Start Chat &rarr;
                        </span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}
      </div>

      {/* ─────────────────────────────────────────────────────────────
          RIGHT ACTIVE CHAT PANE
          ───────────────────────────────────────────────────────────── */}
      {activeConversation ? (
        <div className="flex-1 flex flex-col min-w-0 h-full bg-[#f0f2f5]/40 dark:bg-forest-900/30 relative">
          {/* Active Chat Header */}
          <div className="p-3 border-b border-ivory-200 dark:border-forest-800 bg-white/95 dark:bg-forest-950/95 backdrop-blur-md flex items-center justify-between gap-3 shadow-2xs z-10">
            <div className="flex items-center gap-3 min-w-0">
              {/* Back to list on mobile */}
              <button
                onClick={() => setActiveConversation(null)}
                className="p-1.5 rounded-xl hover:bg-forest-100 dark:hover:bg-forest-900 md:hidden text-forest-600 dark:text-forest-400"
                aria-label="Back to conversations"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>

              {/* Avatar */}
              {activeConversation.is_group ? (
                <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-emerald-600 to-forest-800 flex items-center justify-center text-white shadow-xs shrink-0 font-bold border border-gold-500/30">
                  <Users className="w-5 h-5" />
                </div>
              ) : (
                <div className="relative shrink-0">
                  <div className="w-10 h-10 rounded-2xl bg-forest-200 dark:bg-forest-800 flex items-center justify-center font-bold text-forest-800 dark:text-forest-200 uppercase text-sm shadow-xs">
                    {activeConversation.other_participant?.full_name?.charAt(0) || 'U'}
                  </div>
                  {isContactOnline && (
                    <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-forest-950" />
                  )}
                </div>
              )}

              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <h2 className="font-bold text-sm text-forest-950 dark:text-forest-100 truncate">
                    {activeConversation.is_group
                      ? activeConversation.title
                      : activeConversation.other_participant?.full_name || 'Conversation'}
                  </h2>
                  {!activeConversation.is_group && activeConversation.other_participant?.role && (
                    <span className="text-[10px] px-2 py-0.2 rounded-full font-bold uppercase tracking-wider bg-forest-100 dark:bg-forest-900 text-forest-600 dark:text-forest-400 border border-forest-200 dark:border-forest-800">
                      {activeConversation.other_participant.role}
                    </span>
                  )}
                  {activeConversation.is_group && (
                    <span className="text-[10px] px-2 py-0.2 rounded-full font-bold bg-gold-500/15 text-gold-700 dark:text-gold-300 border border-gold-500/30">
                      Group
                    </span>
                  )}
                </div>

                <p className="text-[11px] text-forest-500 dark:text-forest-400 truncate">
                  {otherTyping ? (
                    <span className="text-emerald-600 dark:text-gold-400 font-semibold animate-pulse">
                      {otherTyping} is typing...
                    </span>
                  ) : activeConversation.is_group ? (
                    `${activeConversation.participants?.length || 2} members: ${
                      activeConversation.participants
                        ?.map((p) => p.full_name?.split(' ')[0])
                        .filter(Boolean)
                        .join(', ') || ''
                    }`
                  ) : isContactOnline ? (
                    <span className="text-emerald-600 dark:text-emerald-400 font-medium">Online</span>
                  ) : (
                    'Offline'
                  )}
                </p>
              </div>
            </div>

            {/* Header Right Actions */}
            <div className="flex items-center gap-1.5 shrink-0">
              {/* In-chat search toggle */}
              <button
                onClick={() => setIsChatSearchOpen((prev) => !prev)}
                className={`p-2 rounded-xl transition-colors ${
                  isChatSearchOpen
                    ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-gold-400'
                    : 'text-forest-500 hover:bg-forest-100 dark:hover:bg-forest-900'
                }`}
                title="Search in this chat"
              >
                <Search className="w-4 h-4" />
              </button>

              {/* Shared Media / Details Drawer Toggle */}
              <button
                onClick={() => setIsDetailsOpen((prev) => !prev)}
                className={`p-2 rounded-xl transition-colors ${
                  isDetailsOpen
                    ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-gold-400'
                    : 'text-forest-500 hover:bg-forest-100 dark:hover:bg-forest-900'
                }`}
                title="Conversation info & shared media"
              >
                <Info className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* In-chat search bar */}
          {isChatSearchOpen && (
            <div className="p-2 border-b border-ivory-200 dark:border-forest-800 bg-white dark:bg-forest-950 flex items-center gap-2">
              <Search className="w-4 h-4 text-forest-400" />
              <input
                type="text"
                placeholder="Search messages in this conversation..."
                value={chatSearchTerm}
                onChange={(e) => setChatSearchTerm(e.target.value)}
                className="flex-1 text-xs bg-transparent focus:outline-none text-forest-950 dark:text-forest-100"
                autoFocus
              />
              {chatSearchTerm && (
                <button
                  onClick={() => setChatSearchTerm('')}
                  className="text-forest-400 hover:text-forest-600"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
          )}

          {/* Active Message Feed & Details Drawer Split */}
          <div className="flex-1 flex min-h-0 relative">
            {/* Messages Scroll Area */}
            <div
              ref={messagesContainerRef}
              className="flex-1 overflow-y-auto p-4 space-y-3"
            >
              {loadingMessages ? (
                <div className="h-full flex items-center justify-center text-xs text-forest-400">
                  <div className="w-6 h-6 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mr-2" />
                  Loading message history...
                </div>
              ) : messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center p-6 text-forest-400 space-y-2">
                  <div className="w-12 h-12 rounded-2xl bg-ivory-100 dark:bg-forest-850 flex items-center justify-center text-forest-300 dark:text-forest-600">
                    <MessageSquare className="w-6 h-6" />
                  </div>
                  <p className="font-semibold text-xs text-forest-700 dark:text-forest-300">
                    No messages yet
                  </p>
                  <p className="text-[11px] max-w-xs">
                    Send a message to start academic collaboration.
                  </p>
                </div>
              ) : (
                messages.map((msg) => {
                  const isMe = msg.sender_id === user?.id;
                  const isDeleted = msg.is_deleted_everyone;
                  const menuOpen = messageActionMenuId === msg.id;

                  return (
                    <div
                      key={msg.id}
                      id={`msg-${msg.id}`}
                      className={`flex flex-col group/msg transition-all duration-300 ${
                        isMe ? 'items-end' : 'items-start'
                      }`}
                    >
                      {/* Message Bubble Container */}
                      <div className="relative max-w-[85%] sm:max-w-[70%]">
                        {/* Hover Action Strip: Dedicated Forward Button + Three-Dot Menu */}
                        {!isDeleted && (
                          <div
                            className={`absolute top-1 ${
                              isMe ? '-left-16' : '-right-16'
                            } opacity-0 group-hover/msg:opacity-100 focus-within:opacity-100 transition-opacity z-20 flex items-center gap-0.5 bg-white/95 dark:bg-forest-900/95 backdrop-blur-xs p-0.5 rounded-lg shadow-xs border border-ivory-200 dark:border-forest-800`}
                          >
                            {/* Dedicated Forward Button directly beside three-dot menu */}
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleOpenForwardModal(msg);
                              }}
                              className="p-1 rounded-md text-forest-600 dark:text-forest-300 hover:text-emerald-700 dark:hover:text-gold-400 hover:bg-ivory-100 dark:hover:bg-forest-800 transition-colors"
                              title="Forward"
                              aria-label="Forward"
                            >
                              <Forward className="w-3.5 h-3.5" />
                            </button>

                            {/* Three-Dot Menu Trigger */}
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setMessageActionMenuId((prev) => (prev === msg.id ? null : msg.id));
                              }}
                              className="p-1 rounded-md text-forest-600 dark:text-forest-300 hover:text-emerald-700 dark:hover:text-gold-400 hover:bg-ivory-100 dark:hover:bg-forest-800 transition-colors"
                              title="More options"
                              aria-label="More options"
                            >
                              <MoreVertical className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}

                        {/* Action Menu Popover */}
                        {menuOpen && (
                          <div
                            className={`absolute top-8 ${
                              isMe ? 'right-0' : 'left-0'
                            } z-30 bg-white dark:bg-forest-900 rounded-xl shadow-xl border border-ivory-200 dark:border-forest-800 py-1 w-44 text-xs`}
                          >
                            <button
                              onClick={() => {
                                setReplyingTo(msg);
                                setMessageActionMenuId(null);
                              }}
                              className="w-full px-3 py-1.5 flex items-center gap-2 hover:bg-ivory-100 dark:hover:bg-forest-800 text-forest-800 dark:text-forest-200"
                            >
                              <Reply className="w-3.5 h-3.5 text-emerald-500" />
                              <span>Reply</span>
                            </button>

                            <button
                              onClick={() => handleCopyText(msg.content)}
                              className="w-full px-3 py-1.5 flex items-center gap-2 hover:bg-ivory-100 dark:hover:bg-forest-800 text-forest-800 dark:text-forest-200"
                            >
                              <Copy className="w-3.5 h-3.5" />
                              <span>Copy Text</span>
                            </button>

                            {isMe && !isDeleted && (
                              <button
                                onClick={() => {
                                  setEditingMessage(msg);
                                  setEditContent(msg.content);
                                  setMessageActionMenuId(null);
                                }}
                                className="w-full px-3 py-1.5 flex items-center gap-2 hover:bg-ivory-100 dark:hover:bg-forest-800 text-forest-800 dark:text-forest-200"
                              >
                                <Edit3 className="w-3.5 h-3.5 text-blue-500" />
                                <span>Edit</span>
                              </button>
                            )}

                            <button
                              onClick={() => {
                                setMessageToDelete(msg);
                                setMessageActionMenuId(null);
                              }}
                              className="w-full px-3 py-1.5 flex items-center gap-2 hover:bg-rose-50 dark:hover:bg-rose-950/40 text-rose-600 dark:text-rose-400"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                              <span>Delete</span>
                            </button>

                            {/* Quick Emoji Reaction Row */}
                            <div className="px-2 pt-1 border-t border-ivory-100 dark:border-forest-800 flex items-center justify-between gap-1">
                              {QUICK_EMOJIS.slice(0, 5).map((emoji, idx) => (
                                <button
                                  key={idx}
                                  onClick={() => handleToggleReaction(msg.id, emoji)}
                                  className="p-1 hover:scale-125 transition-transform text-sm"
                                >
                                  {emoji}
                                </button>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Actual Message Bubble */}
                        <div
                          className={`rounded-2xl p-3 shadow-xs relative ${
                            isMe
                              ? 'bg-emerald-600 dark:bg-emerald-700 text-white rounded-tr-xs'
                              : 'bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 rounded-tl-xs border border-ivory-200 dark:border-forest-800'
                          }`}
                        >
                          {/* Sender Label for Group Chats */}
                          {activeConversation.is_group && !isMe && (
                            <div className="flex items-center gap-1.5 mb-1">
                              <span className="text-[11px] font-bold text-emerald-700 dark:text-gold-400">
                                {msg.sender_name || 'Member'}
                              </span>
                              {msg.sender_role && (
                                <span className="text-[9px] px-1.5 py-0.2 rounded font-semibold uppercase tracking-wider bg-black/5 dark:bg-white/10 text-forest-600 dark:text-forest-300">
                                  {msg.sender_role}
                                </span>
                              )}
                            </div>
                          )}

                          {/* Forwarded Header */}
                          {msg.is_forwarded && (
                            <div
                              className={`text-[10px] italic flex items-center gap-1 mb-1 ${
                                isMe ? 'text-white/80' : 'text-forest-400'
                              }`}
                            >
                              <Forward className="w-3 h-3" />
                              <span>Forwarded</span>
                            </div>
                          )}

                          {/* Quoted Reply Banner */}
                          {msg.reply_to_message && (
                            <div
                              onClick={() => scrollToQuotedMessage(msg.reply_to_message.id)}
                              className={`mb-2 p-2 rounded-xl text-xs cursor-pointer border-l-3 transition-colors ${
                                isMe
                                  ? 'bg-black/15 border-gold-300 text-white hover:bg-black/25'
                                  : 'bg-ivory-100 dark:bg-forest-950 border-emerald-600 text-forest-900 dark:text-forest-100 hover:bg-ivory-200'
                              }`}
                            >
                              <span className="font-bold block text-[10px] opacity-90 text-gold-300 dark:text-gold-400">
                                {msg.reply_to_message.sender_name}
                              </span>
                              <p className="truncate text-[11px] opacity-85">
                                {msg.reply_to_message.content || 'Attachment'}
                              </p>
                            </div>
                          )}

                          {/* Message Content */}
                          {isDeleted ? (
                            <p className="italic text-xs opacity-75 flex items-center gap-1.5">
                              <AlertCircle className="w-3.5 h-3.5" />
                              <span>This message was deleted</span>
                            </p>
                          ) : (
                            <p className="text-xs sm:text-sm whitespace-pre-wrap break-words leading-relaxed">
                              {msg.content}
                            </p>
                          )}

                          {/* Attachments Section */}
                          {msg.attachments?.length > 0 && !isDeleted && (
                            <div className="mt-2 space-y-2">
                              {msg.attachments.map((rawAtt, idx) => {
                                const att = rawAtt?.attachment ? { ...rawAtt.attachment, ...rawAtt } : (rawAtt || {});
                                const rawUrl = att.url || (att.stored_name ? `/api/chat/attachments/${att.stored_name}` : '');
                                const fileName = att.file_name || 'Document';
                                const isImg =
                                  att.category === 'image' ||
                                  ['png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'].includes(
                                    att.file_type?.toLowerCase()
                                  );

                                if (isImg) {
                                  return (
                                    <ChatImageAttachment
                                      key={idx}
                                      att={att}
                                      onImageClick={(targetAtt) => setLightboxAttachment(targetAtt)}
                                    />
                                  );
                                }

                                return (
                                  <a
                                    key={idx}
                                    href={getAuthMediaUrl(rawUrl, true)}
                                    download={fileName}
                                    target="_blank"
                                    rel="noreferrer"
                                    className={`p-2.5 rounded-xl flex items-center justify-between gap-3 text-xs transition-colors ${
                                      isMe
                                        ? 'bg-black/20 hover:bg-black/30 text-white'
                                        : 'bg-ivory-100 dark:bg-forest-950 hover:bg-ivory-200 text-forest-900 dark:text-ivory-100'
                                    }`}
                                  >
                                    <div className="flex items-center gap-2.5 min-w-0">
                                      <FileText className="w-5 h-5 text-gold-400 shrink-0" />
                                      <div className="truncate">
                                        <span className="font-semibold block truncate">
                                          {fileName}
                                        </span>
                                        <span className="text-[10px] opacity-75">
                                          {att.file_size
                                            ? att.file_size > 1024 * 1024
                                              ? `${(att.file_size / (1024 * 1024)).toFixed(1)} MB`
                                              : `${Math.round(att.file_size / 1024)} KB`
                                            : 'Document'}
                                        </span>
                                      </div>
                                    </div>
                                    <Download className="w-4 h-4 shrink-0 opacity-80" />
                                  </a>
                                );
                              })}
                            </div>
                          )}

                          {/* Metadata row: time, edited, tick status */}
                          <div
                            className={`flex items-center justify-end gap-1 mt-1 text-[10px] ${
                              isMe ? 'text-white/80' : 'text-forest-400'
                            }`}
                          >
                            {msg.is_edited && <span className="italic mr-0.5">edited</span>}
                            <span>{formatTime(msg.created_at)}</span>

                            {isMe && (
                              <span className="ml-1">
                                {msg.status === 'read' ? (
                                  <CheckCheck className="w-3.5 h-3.5 text-gold-300" />
                                ) : msg.status === 'delivered' ? (
                                  <CheckCheck className="w-3.5 h-3.5 text-white/80" />
                                ) : (
                                  <Check className="w-3.5 h-3.5 text-white/80" />
                                )}
                              </span>
                            )}
                          </div>
                        </div>

                        {/* Emoji Reactions Docked to Bubble */}
                        {msg.reactions?.length > 0 && !isDeleted && (
                          <div
                            className={`flex flex-wrap gap-1 mt-1 ${
                              isMe ? 'justify-end' : 'justify-start'
                            }`}
                          >
                            {Object.entries(
                              msg.reactions.reduce((acc, r) => {
                                acc[r.emoji] = (acc[r.emoji] || 0) + 1;
                                return acc;
                              }, {})
                            ).map(([emoji, count], idx) => {
                              const iReacted = msg.reactions.some(
                                (r) => r.emoji === emoji && r.user_id === user?.id
                              );
                              return (
                                <button
                                  key={idx}
                                  onClick={() => handleToggleReaction(msg.id, emoji)}
                                  className={`px-2 py-0.5 rounded-full text-xs flex items-center gap-1 shadow-2xs transition-transform hover:scale-110 ${
                                    iReacted
                                      ? 'bg-emerald-100 dark:bg-emerald-950/60 border border-emerald-500/40 text-emerald-800 dark:text-emerald-300'
                                      : 'bg-white dark:bg-forest-850 border border-ivory-200 dark:border-forest-800 text-forest-700 dark:text-forest-300'
                                  }`}
                                >
                                  <span>{emoji}</span>
                                  {count > 1 && <span className="font-bold text-[10px]">{count}</span>}
                                </button>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Shared Media, Documents & Links Drawer */}
            {isDetailsOpen && (
              <div className="w-72 lg:w-80 border-l border-ivory-200 dark:border-forest-800 bg-white dark:bg-forest-950 flex flex-col h-full animate-in slide-in-from-right duration-200 z-10 shrink-0">
                <div className="p-3.5 border-b border-ivory-200 dark:border-forest-800 flex items-center justify-between">
                  <h3 className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
                    Shared Content
                  </h3>
                  <button
                    onClick={() => setIsDetailsOpen(false)}
                    className="p-1 rounded-lg text-forest-400 hover:text-forest-600"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                {/* Tabs */}
                <div className="flex border-b border-ivory-200 dark:border-forest-800 text-xs font-semibold">
                  {['media', 'docs', 'links'].map((tab) => (
                    <button
                      key={tab}
                      onClick={() => setDetailsTab(tab)}
                      className={`flex-1 py-2 text-center capitalize transition-colors ${
                        detailsTab === tab
                          ? 'border-b-2 border-emerald-600 text-emerald-700 dark:text-gold-400 font-bold'
                          : 'text-forest-500 hover:text-forest-800'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>

                {/* Content */}
                <div className="flex-1 overflow-y-auto p-3">
                  {loadingMedia ? (
                    <div className="text-center py-8 text-xs text-forest-400">Loading...</div>
                  ) : detailsTab === 'media' ? (
                    mediaData.media.length === 0 ? (
                      <p className="text-center py-8 text-xs text-forest-400">No media shared yet</p>
                    ) : (
                      <div className="grid grid-cols-3 gap-2">
                        {mediaData.media.map((img, idx) => (
                          <div
                            key={idx}
                            onClick={() =>
                              setLightboxAttachment({
                                ...img,
                                previewUrl: getAuthMediaUrl(img.url)
                              })
                            }
                            className="aspect-square rounded-xl overflow-hidden cursor-pointer relative group/thumb border border-ivory-200 dark:border-forest-800"
                          >
                            <img
                              src={getAuthMediaUrl(img.url)}
                              alt=""
                              className="w-full h-full object-cover group-hover/thumb:scale-105 transition-transform"
                            />
                          </div>
                        ))}
                      </div>
                    )
                  ) : detailsTab === 'docs' ? (
                    mediaData.documents.length === 0 ? (
                      <p className="text-center py-8 text-xs text-forest-400">No documents shared yet</p>
                    ) : (
                      <div className="space-y-2">
                        {mediaData.documents.map((doc, idx) => (
                          <a
                            key={idx}
                            href={getAuthMediaUrl(doc.url, true)}
                            download={doc.file_name}
                            target="_blank"
                            rel="noreferrer"
                            className="p-2 rounded-xl bg-ivory-50 dark:bg-forest-900 hover:bg-ivory-100 flex items-center justify-between text-xs transition-colors border border-ivory-200 dark:border-forest-850"
                          >
                            <div className="flex items-center gap-2 truncate">
                              <FileText className="w-4 h-4 text-gold-500 shrink-0" />
                              <span className="truncate font-medium">{doc.file_name}</span>
                            </div>
                            <Download className="w-3.5 h-3.5 text-forest-400 shrink-0" />
                          </a>
                        ))}
                      </div>
                    )
                  ) : mediaData.links.length === 0 ? (
                    <p className="text-center py-8 text-xs text-forest-400">No web links shared yet</p>
                  ) : (
                    <div className="space-y-2">
                      {mediaData.links.map((link, idx) => (
                        <a
                          key={idx}
                          href={link.url}
                          target="_blank"
                          rel="noreferrer"
                          className="p-2.5 rounded-xl bg-ivory-50 dark:bg-forest-900 hover:bg-ivory-100 flex items-start gap-2 text-xs transition-colors border border-ivory-200 dark:border-forest-850"
                        >
                          <ExternalLink className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                          <div className="truncate">
                            <span className="font-semibold block truncate text-emerald-700 dark:text-emerald-400">
                              {link.url}
                            </span>
                            <span className="text-[10px] text-forest-400">{formatTime(link.created_at)}</span>
                          </div>
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* ─────────────────────────────────────────────────────────────
              MESSAGE INPUT & BOTTOM BAR
              ───────────────────────────────────────────────────────────── */}
          <div className="p-3 bg-white/95 dark:bg-forest-950/95 border-t border-ivory-200 dark:border-forest-800 space-y-2 shadow-sm">
            {/* Replying Banner */}
            {replyingTo && (
              <div className="p-2 rounded-xl bg-forest-100/70 dark:bg-forest-900/70 border-l-4 border-emerald-600 flex items-center justify-between text-xs">
                <div className="truncate">
                  <span className="font-bold text-emerald-700 dark:text-gold-400 block text-[11px]">
                    Replying to {replyingTo.sender_name}
                  </span>
                  <p className="truncate text-forest-600 dark:text-forest-300 text-xs">
                    {replyingTo.content || 'Attachment'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setReplyingTo(null)}
                  className="p-1 text-forest-400 hover:text-rose-500"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Pending Attachments Strip */}
            {pendingAttachments.length > 0 && (
              <div className="flex items-center gap-2 overflow-x-auto py-1.5 scrollbar-thin">
                {pendingAttachments.map((att, idx) => (
                  <div
                    key={idx}
                    className="p-1.5 pr-2.5 rounded-2xl bg-forest-100/90 dark:bg-forest-900 border border-forest-200 dark:border-forest-800 flex items-center gap-2.5 text-xs shrink-0 shadow-2xs group/att relative"
                  >
                    {att.category === 'image' ? (
                      <div className="w-10 h-10 rounded-xl overflow-hidden bg-forest-950/20 border border-black/10 dark:border-white/10 shrink-0">
                        <img
                          src={att.localPreviewUrl || getAuthMediaUrl(att.url)}
                          alt={att.file_name}
                          className="w-full h-full object-cover"
                        />
                      </div>
                    ) : (
                      <div className="w-10 h-10 rounded-xl bg-gold-500/15 text-gold-600 dark:text-gold-400 flex items-center justify-center shrink-0 border border-gold-500/30">
                        <FileText className="w-5 h-5" />
                      </div>
                    )}
                    <div className="max-w-[140px] sm:max-w-[180px] min-w-0">
                      <span className="font-semibold block truncate text-xs text-forest-950 dark:text-forest-100">
                        {att.file_name}
                      </span>
                      <span className="text-[10px] text-forest-500 dark:text-forest-400 block truncate">
                        {att.file_size
                          ? att.file_size > 1024 * 1024
                            ? `${(att.file_size / (1024 * 1024)).toFixed(1)} MB`
                            : `${Math.round(att.file_size / 1024)} KB`
                          : att.category || 'File'}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() =>
                        setPendingAttachments((prev) => prev.filter((_, i) => i !== idx))
                      }
                      className="p-1 rounded-full text-forest-400 hover:text-rose-500 hover:bg-rose-500/10 transition-colors ml-1"
                      title="Remove attachment"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}

            {/* Upload Progress Bar */}
            {uploadingAttachment && (
              <div className="w-full bg-ivory-200 dark:bg-forest-800 rounded-full h-1.5 overflow-hidden">
                <div
                  className="bg-emerald-500 h-1.5 transition-all duration-200"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}

            {/* Edit Message Banner */}
            {editingMessage && (
              <div className="p-2 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 flex items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-1.5 text-blue-700 dark:text-blue-300">
                  <Edit3 className="w-4 h-4" />
                  <span>Editing message</span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => {
                      setEditingMessage(null);
                      setEditContent('');
                    }}
                    className="text-forest-400 hover:text-forest-600"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleSaveEdit}
                    className="px-2.5 py-1 rounded-lg bg-blue-600 text-white font-bold"
                  >
                    Save
                  </button>
                </div>
              </div>
            )}

            {/* Input Form */}
            <form onSubmit={handleSendMessage} className="flex items-center gap-2 relative">
              {/* Attachment Popover & Trigger Button */}
              <div className="relative" ref={attachmentMenuRef}>
                <button
                  type="button"
                  onClick={() => setIsAttachmentMenuOpen((prev) => !prev)}
                  disabled={uploadingAttachment}
                  className={`p-2.5 rounded-xl transition-all shrink-0 ${
                    isAttachmentMenuOpen
                      ? 'bg-emerald-600 text-white shadow-sm'
                      : 'text-forest-500 hover:text-emerald-700 dark:hover:text-gold-400 hover:bg-ivory-100 dark:hover:bg-forest-900'
                  }`}
                  title="Attach files, photos or take photo"
                  aria-label="Attach files"
                  aria-expanded={isAttachmentMenuOpen}
                >
                  <Paperclip className="w-5 h-5" />
                </button>

                {/* ChatGPT-style Attachment Menu Popover */}
                {isAttachmentMenuOpen && (
                  <div className="absolute bottom-12 left-0 z-40 bg-white dark:bg-forest-950 rounded-2xl shadow-2xl border border-ivory-200 dark:border-forest-800 p-2 w-64 text-xs space-y-1 animate-in fade-in slide-in-from-bottom-2 duration-150">
                    <div className="px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-forest-400">
                      Add to message
                    </div>

                    {/* 1. Upload Photos */}
                    <button
                      type="button"
                      onClick={() => {
                        setIsAttachmentMenuOpen(false);
                        photoInputRef.current?.click();
                      }}
                      className="w-full p-2.5 rounded-xl flex items-center gap-3 hover:bg-ivory-100 dark:hover:bg-forest-900 transition-colors text-left group"
                    >
                      <div className="w-8 h-8 rounded-xl bg-emerald-100 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400 flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform">
                        <ImageIcon className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <span className="font-bold text-forest-950 dark:text-forest-100 block">
                          Upload Photos
                        </span>
                        <span className="text-[10px] text-forest-400 block truncate">
                          PNG, JPG, WEBP, GIF (multiple)
                        </span>
                      </div>
                    </button>

                    {/* 2. Upload Files / Documents */}
                    <button
                      type="button"
                      onClick={() => {
                        setIsAttachmentMenuOpen(false);
                        docInputRef.current?.click();
                      }}
                      className="w-full p-2.5 rounded-xl flex items-center gap-3 hover:bg-ivory-100 dark:hover:bg-forest-900 transition-colors text-left group"
                    >
                      <div className="w-8 h-8 rounded-xl bg-gold-100 dark:bg-gold-950/60 text-gold-600 dark:text-gold-400 flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform">
                        <FileText className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <span className="font-bold text-forest-950 dark:text-forest-100 block">
                          Upload Files
                        </span>
                        <span className="text-[10px] text-forest-400 block truncate">
                          PDF, Word, Excel, PPT, Zip
                        </span>
                      </div>
                    </button>

                    {/* 3. Camera / Take Photo */}
                    <button
                      type="button"
                      onClick={() => {
                        setIsAttachmentMenuOpen(false);
                        setIsCameraOpen(true);
                      }}
                      className="w-full p-2.5 rounded-xl flex items-center gap-3 hover:bg-ivory-100 dark:hover:bg-forest-900 transition-colors text-left group"
                    >
                      <div className="w-8 h-8 rounded-xl bg-forest-100 dark:bg-forest-900 text-emerald-700 dark:text-gold-400 flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform">
                        <Camera className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <span className="font-bold text-forest-950 dark:text-forest-100 block">
                          Camera
                        </span>
                        <span className="text-[10px] text-forest-400 block truncate">
                          Capture from your device
                        </span>
                      </div>
                    </button>
                  </div>
                )}
              </div>

              {/* Hidden File Inputs */}
              <input
                type="file"
                ref={photoInputRef}
                onChange={handleUploadFiles}
                className="hidden"
                accept="image/png,image/jpeg,image/jpg,image/webp,image/gif,image/svg+xml"
                multiple
              />
              <input
                type="file"
                ref={docInputRef}
                onChange={handleUploadFiles}
                className="hidden"
                accept=".pdf,.doc,.docx,.txt,.csv,.xlsx,.pptx,.zip,.mp3,.mp4,.wav"
                multiple
              />

              {/* Text Input */}
              <input
                type="text"
                value={editingMessage ? editContent : newMessage}
                onChange={editingMessage ? (e) => setEditContent(e.target.value) : handleInputChange}
                placeholder={
                  editingMessage
                    ? 'Edit your message...'
                    : 'Type a message (Enter to send)...'
                }
                className="flex-1 py-2.5 px-4 rounded-xl text-xs sm:text-sm bg-ivory-100/70 dark:bg-forest-900/60 border border-ivory-200 dark:border-forest-800 text-forest-950 dark:text-forest-100 placeholder-forest-400 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />

              {/* Send Button */}
              <button
                type="submit"
                disabled={
                  (!newMessage.trim() && pendingAttachments.length === 0) || sending || uploadingAttachment
                }
                className="p-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-forest-800 hover:from-emerald-700 hover:to-forest-900 text-white shadow-xs disabled:opacity-40 transition-all shrink-0"
                title="Send Message"
              >
                {sending ? (
                  <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </button>
            </form>
          </div>
        </div>
      ) : (
        /* Empty State when no conversation is selected */
        <div className="hidden md:flex flex-1 flex-col items-center justify-center p-8 text-center bg-ivory-50/50 dark:bg-forest-980/50">
          <div className="w-16 h-16 rounded-3xl bg-forest-100 dark:bg-forest-900 flex items-center justify-center text-emerald-600 dark:text-gold-400 mb-4 shadow-sm">
            <MessageSquare className="w-8 h-8" />
          </div>
          <h2 className="font-serif font-bold text-lg text-forest-950 dark:text-forest-100 mb-1">
            EduPredict Real-Time Academic Chat
          </h2>
          <p className="text-xs text-forest-500 dark:text-forest-400 max-w-sm mb-4">
            Select an existing conversation, start a chat from the Available Users directory, or create a study group to collaborate.
          </p>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setSidebarMode('users')}
              className="px-4 py-2 rounded-xl bg-forest-900 hover:bg-forest-800 text-white font-bold text-xs shadow-xs transition-colors flex items-center gap-1.5"
            >
              <Users className="w-4 h-4 text-gold-400" />
              <span>Browse Available Users</span>
            </button>
            <button
              onClick={() => setIsGroupModalOpen(true)}
              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs shadow-xs transition-colors flex items-center gap-1.5"
            >
              <Plus className="w-4 h-4" />
              <span>Create Group</span>
            </button>
          </div>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────
          CAMERA CAPTURE MODAL
          ───────────────────────────────────────────────────────────── */}
      <CameraCaptureModal
        isOpen={isCameraOpen}
        onClose={() => setIsCameraOpen(false)}
        onPhotoCaptured={(file) => handleUploadFiles(file)}
      />

      {/* ─────────────────────────────────────────────────────────────
          CREATE STUDY GROUP MODAL
          ───────────────────────────────────────────────────────────── */}
      {isGroupModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs">
          <div className="bg-white dark:bg-forest-950 rounded-2xl shadow-2xl border border-ivory-200 dark:border-forest-800 w-full max-w-md overflow-hidden flex flex-col max-h-[85vh] animate-in fade-in zoom-in-95 duration-150">
            {/* Modal Header */}
            <div className="p-4 border-b border-ivory-200 dark:border-forest-800 flex items-center justify-between bg-ivory-50 dark:bg-forest-900/60">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-emerald-600/10 dark:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
                  <Users className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
                    Create Study Group
                  </h3>
                  <p className="text-[11px] text-forest-500">
                    Collaborate with students and instructors
                  </p>
                </div>
              </div>
              <button
                onClick={() => {
                  setIsGroupModalOpen(false);
                  setGroupTitle('');
                  setSelectedParticipants([]);
                }}
                className="p-1 rounded-lg text-forest-400 hover:text-forest-700 dark:hover:text-forest-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-4 space-y-4 overflow-y-auto flex-1">
              {/* Group Name */}
              <div>
                <label className="block text-xs font-bold text-forest-700 dark:text-forest-300 mb-1.5">
                  Group Subject / Topic Name *
                </label>
                <input
                  type="text"
                  value={groupTitle}
                  onChange={(e) => setGroupTitle(e.target.value)}
                  placeholder="e.g. Data Structures Discussion, AI Project Team"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-ivory-300 dark:border-forest-800 bg-white dark:bg-forest-900 text-xs focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                />
              </div>

              {/* Select Members */}
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-bold text-forest-700 dark:text-forest-300">
                    Select Participants ({selectedParticipants.length} selected) *
                  </label>
                  <span className="text-[10px] text-forest-400">At least 1 required</span>
                </div>

                {/* Filter Search */}
                <div className="relative mb-2">
                  <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-forest-400" />
                  <input
                    type="text"
                    value={groupSearch}
                    onChange={(e) => setGroupSearch(e.target.value)}
                    placeholder="Search users by name or role..."
                    className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-ivory-300 dark:border-forest-800 bg-ivory-50 dark:bg-forest-900 text-xs focus:outline-none"
                  />
                </div>

                {/* Members Checklist */}
                <div className="max-h-56 overflow-y-auto divide-y divide-ivory-100 dark:divide-forest-850 border border-ivory-200 dark:border-forest-800 rounded-xl">
                  {contacts
                    .filter((c) => {
                      if (user?.role === 'student' && c.role?.toLowerCase() !== 'instructor') {
                        return false;
                      }
                      if (!groupSearch.trim()) return true;
                      const q = groupSearch.toLowerCase();
                      return (
                        (c.full_name || '').toLowerCase().includes(q) ||
                        (c.role || '').toLowerCase().includes(q)
                      );
                    })
                    .map((contact) => {
                      const isSelected = selectedParticipants.includes(contact.id);
                      return (
                        <label
                          key={contact.id}
                          className={`flex items-center justify-between p-2.5 hover:bg-ivory-50 dark:hover:bg-forest-900 cursor-pointer transition-colors ${
                            isSelected ? 'bg-emerald-50/50 dark:bg-emerald-950/20' : ''
                          }`}
                        >
                          <div className="flex items-center gap-2.5 min-w-0">
                            <div className="w-8 h-8 rounded-xl bg-forest-200 dark:bg-forest-800 flex items-center justify-center font-bold text-xs uppercase text-forest-800 dark:text-forest-200 shrink-0">
                              {contact.full_name?.charAt(0) || 'U'}
                            </div>
                            <div className="truncate">
                              <p className="font-bold text-xs text-forest-950 dark:text-forest-100 truncate">
                                {contact.full_name}
                              </p>
                              <div className="flex items-center gap-1.5 text-[10px] text-forest-400">
                                <span className="capitalize">{contact.role}</span>
                                {onlineUserIds.has(contact.id) && (
                                  <span className="text-emerald-500 font-semibold">&bull; Online</span>
                                )}
                              </div>
                            </div>
                          </div>
                          <input
                            type="checkbox"
                            checked={isSelected}
                            onChange={() => {
                              setSelectedParticipants((prev) =>
                                isSelected ? prev.filter((id) => id !== contact.id) : [...prev, contact.id]
                              );
                            }}
                            className="w-4 h-4 rounded text-emerald-600 focus:ring-emerald-500 border-ivory-300 dark:border-forest-700"
                          />
                        </label>
                      );
                    })}
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-3.5 border-t border-ivory-200 dark:border-forest-800 flex items-center justify-end gap-2 bg-ivory-50 dark:bg-forest-900/60">
              <button
                type="button"
                onClick={() => {
                  setIsGroupModalOpen(false);
                  setGroupTitle('');
                  setSelectedParticipants([]);
                }}
                className="px-3.5 py-1.5 rounded-xl border border-ivory-300 dark:border-forest-700 text-xs font-semibold text-forest-600 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-850"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleCreateGroup}
                disabled={creatingGroup || !groupTitle.trim() || selectedParticipants.length === 0}
                className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-bold text-xs shadow-xs transition-colors flex items-center gap-1.5"
              >
                {creatingGroup ? (
                  <>
                    <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Creating...</span>
                  </>
                ) : (
                  <>
                    <Users className="w-3.5 h-3.5" />
                    <span>Create Group</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────
          DELETE MESSAGE CONFIRMATION MODAL
          ───────────────────────────────────────────────────────────── */}
      {messageToDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs">
          <div className="bg-white dark:bg-forest-950 rounded-2xl shadow-xl border border-ivory-200 dark:border-forest-800 p-5 max-w-sm w-full space-y-4">
            <div className="flex items-center gap-3 text-rose-600">
              <div className="w-9 h-9 rounded-xl bg-rose-50 dark:bg-rose-950/50 flex items-center justify-center">
                <Trash2 className="w-5 h-5" />
              </div>
              <h3 className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
                Delete Message?
              </h3>
            </div>
            <p className="text-xs text-forest-600 dark:text-forest-300 leading-relaxed">
              Are you sure you want to delete this message?
            </p>
            <div className="flex flex-col gap-2 pt-2">
              {messageToDelete.sender_id === user?.id && !messageToDelete.is_deleted_everyone && (
                <button
                  type="button"
                  onClick={() => handleConfirmDelete('everyone')}
                  className="w-full py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs transition-colors"
                >
                  Delete for Everyone
                </button>
              )}
              <button
                type="button"
                onClick={() => handleConfirmDelete('me')}
                className="w-full py-2 rounded-xl bg-forest-100 hover:bg-forest-200 dark:bg-forest-900 dark:hover:bg-forest-800 text-forest-900 dark:text-forest-100 font-bold text-xs transition-colors"
              >
                Delete for Me
              </button>
              <button
                type="button"
                onClick={() => setMessageToDelete(null)}
                className="w-full py-2 text-forest-500 hover:text-forest-700 text-xs font-semibold"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────
          FORWARD MESSAGE MODAL
          ───────────────────────────────────────────────────────────── */}
      {messageToForward && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs">
          <div className="bg-white dark:bg-forest-950 rounded-2xl shadow-2xl border border-ivory-200 dark:border-forest-800 w-full max-w-md overflow-hidden flex flex-col max-h-[85vh]">
            <div className="p-4 border-b border-ivory-200 dark:border-forest-800 flex items-center justify-between">
              <h3 className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
                Forward Message
              </h3>
              <button
                onClick={() => setMessageToForward(null)}
                className="text-forest-400 hover:text-forest-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 space-y-3 overflow-y-auto flex-1">
              {/* Message Snippet Preview */}
              <div className="p-3 rounded-xl bg-ivory-100 dark:bg-forest-900 text-xs border border-ivory-200 dark:border-forest-800">
                <span className="font-bold text-[10px] text-forest-400 block mb-1">
                  Message Preview:
                </span>
                <p className="line-clamp-2 text-forest-800 dark:text-forest-200">
                  {messageToForward.content || '📎 Attachment'}
                </p>
                {messageToForward.attachments?.length > 0 && (
                  <span className="text-[10px] text-emerald-600 dark:text-gold-400 font-semibold mt-1.5 flex items-center gap-1">
                    <Paperclip className="w-3 h-3" />
                    {messageToForward.attachments.length} attachment{messageToForward.attachments.length > 1 ? 's' : ''} included
                  </span>
                )}
              </div>

              {/* Destination Selector Tabs */}
              <div className="grid grid-cols-2 p-1 rounded-xl bg-ivory-100 dark:bg-forest-900 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setForwardDestinationType('conversation');
                    setForwardTargetId('');
                  }}
                  className={`py-1.5 rounded-lg transition-all ${
                    forwardDestinationType === 'conversation'
                      ? 'bg-white dark:bg-forest-800 text-forest-950 dark:text-forest-100 shadow-xs'
                      : 'text-forest-500'
                  }`}
                >
                  Active Chats
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setForwardDestinationType('contact');
                    setForwardTargetId('');
                  }}
                  className={`py-1.5 rounded-lg transition-all ${
                    forwardDestinationType === 'contact'
                      ? 'bg-white dark:bg-forest-800 text-forest-950 dark:text-forest-100 shadow-xs'
                      : 'text-forest-500'
                  }`}
                >
                  All Users
                </button>
              </div>

              {/* Search Destination */}
              <input
                type="text"
                placeholder="Search destination..."
                value={forwardSearch}
                onChange={(e) => setForwardSearch(e.target.value)}
                className="w-full px-3 py-2 rounded-xl text-xs bg-ivory-50 dark:bg-forest-900 border border-ivory-200 dark:border-forest-800 text-forest-950 dark:text-forest-100 focus:outline-none"
              />

              {/* Destination List */}
              <div className="max-h-52 overflow-y-auto divide-y divide-ivory-100 dark:divide-forest-850 border border-ivory-200 dark:border-forest-800 rounded-xl">
                {forwardDestinationType === 'conversation'
                  ? conversations
                      .filter((c) => {
                        if (user?.role === 'student') {
                          const parts = c.participants || [];
                          if (parts.some((p) => p.role?.toLowerCase() === 'admin')) return false;
                        }
                        const name = (c.is_group ? c.title : c.other_participant?.full_name || '').toLowerCase();
                        return name.includes(forwardSearch.toLowerCase());
                      })
                      .map((conv) => (
                        <div
                          key={conv.id}
                          onClick={() => setForwardTargetId(String(conv.id))}
                          className={`p-2.5 flex items-center justify-between cursor-pointer text-xs ${
                            forwardTargetId === String(conv.id)
                              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 font-bold'
                              : 'hover:bg-ivory-50 dark:hover:bg-forest-900'
                          }`}
                        >
                          <span className="truncate">
                            {conv.is_group ? conv.title : conv.other_participant?.full_name}
                          </span>
                          {forwardTargetId === String(conv.id) && (
                            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                          )}
                        </div>
                      ))
                  : contacts
                      .filter((c) => {
                        if (user?.role === 'student' && c.role?.toLowerCase() !== 'instructor') {
                          return false;
                        }
                        return (c.full_name || '').toLowerCase().includes(forwardSearch.toLowerCase());
                      })
                      .map((contact) => (
                        <div
                          key={contact.id}
                          onClick={() => setForwardTargetId(String(contact.id))}
                          className={`p-2.5 flex items-center justify-between cursor-pointer text-xs ${
                            forwardTargetId === String(contact.id)
                              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 font-bold'
                              : 'hover:bg-ivory-50 dark:hover:bg-forest-900'
                          }`}
                        >
                          <div className="truncate">
                            <span className="truncate">{contact.full_name}</span>
                            <span className="text-[10px] text-forest-400 block capitalize">
                              {contact.role}
                            </span>
                          </div>
                          {forwardTargetId === String(contact.id) && (
                            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                          )}
                        </div>
                      ))}
              </div>
            </div>

            <div className="p-3 border-t border-ivory-200 dark:border-forest-800 flex items-center justify-end gap-2 bg-ivory-50 dark:bg-forest-900">
              <button
                type="button"
                onClick={() => setMessageToForward(null)}
                className="px-3 py-1.5 text-xs text-forest-500 hover:text-forest-700"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmForward}
                disabled={!forwardTargetId || forwarding}
                className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-bold text-xs transition-colors flex items-center gap-1.5"
              >
                {forwarding ? (
                  <span>Forwarding...</span>
                ) : (
                  <>
                    <Forward className="w-3.5 h-3.5" />
                    <span>Send Forward</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────
          FULL-SCREEN IMAGE LIGHTBOX MODAL
          ───────────────────────────────────────────────────────────── */}
      {lightboxAttachment && (
        <div
          onClick={() => setLightboxAttachment(null)}
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/90 backdrop-blur-md animate-in fade-in duration-200"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="relative max-w-4xl w-full bg-forest-950/90 rounded-2xl overflow-hidden border border-white/10 shadow-2xl flex flex-col"
          >
            {/* Lightbox Topbar */}
            <div className="p-3.5 border-b border-white/10 flex items-center justify-between text-white">
              <div className="truncate mr-4">
                <span className="font-semibold text-xs block truncate">
                  {lightboxAttachment.file_name}
                </span>
                <span className="text-[10px] text-forest-400">
                  {lightboxAttachment.file_size
                    ? `${Math.round(lightboxAttachment.file_size / 1024)} KB`
                    : 'Image Preview'}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <a
                  href={getAuthMediaUrl(lightboxAttachment.url, true)}
                  download={lightboxAttachment.file_name}
                  className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs inline-flex items-center gap-1.5 transition-colors"
                >
                  <Download className="w-3.5 h-3.5" /> Download
                </a>
                <button
                  type="button"
                  onClick={() => setLightboxAttachment(null)}
                  className="p-1 rounded-lg text-forest-300 hover:text-white"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Lightbox Image View */}
            <div className="p-4 flex items-center justify-center max-h-[82vh] overflow-auto">
              <img
                src={lightboxAttachment.previewUrl || getAuthMediaUrl(lightboxAttachment.url)}
                alt={lightboxAttachment.file_name}
                className="max-w-full max-h-[78vh] object-contain rounded-lg shadow-lg"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Chat;
