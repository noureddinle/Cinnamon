import { createRealtimeTokenContract } from "./http/meetings/create-realtime-token.js";
import { revokeWorkspaceInvitationContract } from "./http/workspaces/revoke-invitation.js";
import { listNoteVersionsContract } from "./http/notes/list-note-versions.js";
import { deleteNoteContract } from "./http/notes/delete-note.js";
import { updateIntegrationContract } from "./http/integrations/update-integration.js";
import { registerContract } from "./http/auth/register.js";
import { loginContract } from "./http/auth/login.js";
import { refreshTokenContract } from "./http/auth/refresh-token.js";
import { logoutContract } from "./http/auth/logout.js";
import { getCurrentUserContract } from "./http/auth/me.js";
import { updateProfileContract } from "./http/users/update-profile.js";
import { createWorkspaceContract } from "./http/workspaces/create-workspace.js";
import { listWorkspacesContract } from "./http/workspaces/list-workspaces.js";
import { getWorkspaceContract } from "./http/workspaces/get-workspace.js";
import { updateWorkspaceContract } from "./http/workspaces/update-workspace.js";
import { deleteWorkspaceContract } from "./http/workspaces/delete-workspace.js";
import { listWorkspaceMembersContract } from "./http/workspaces/list-members.js";
import { inviteWorkspaceMemberContract } from "./http/workspaces/invite-member.js";
import { listWorkspaceInvitationsContract } from "./http/workspaces/list-invitations.js";
import { acceptInvitationContract } from "./http/workspaces/accept-invitation.js";
import { updateWorkspaceMemberContract } from "./http/workspaces/update-member.js";
import { removeWorkspaceMemberContract } from "./http/workspaces/remove-member.js";
import { createMeetingContract } from "./http/meetings/create-meeting.js";
import { listMeetingsContract } from "./http/meetings/list-meetings.js";
import { getMeetingContract } from "./http/meetings/get-meeting.js";
import { updateMeetingContract } from "./http/meetings/update-meeting.js";
import { deleteMeetingContract } from "./http/meetings/delete-meeting.js";
import { processMeetingContract } from "./http/meetings/process-meeting.js";
import { getMeetingTranscriptContract } from "./http/meetings/get-transcript.js";
import { getMeetingAnalysisContract } from "./http/meetings/get-analysis.js";
import { listMeetingParticipantsContract } from "./http/meetings/list-participants.js";
import { createNoteContract } from "./http/notes/create-note.js";
import { listNotesContract } from "./http/notes/list-notes.js";
import { getNoteContract } from "./http/notes/get-note.js";
import { updateNoteContract } from "./http/notes/update-note.js";
import { enhanceNoteContract } from "./http/notes/enhance-note.js";
import { listActionItemsContract } from "./http/action-items/list-action-items.js";
import { updateActionItemContract } from "./http/action-items/update-action-item.js";
import { createChatThreadContract } from "./http/chat/create-thread.js";
import { listChatThreadsContract } from "./http/chat/list-threads.js";
import { listChatMessagesContract } from "./http/chat/list-messages.js";
import { askQuestionContract } from "./http/chat/ask-question.js";
import { listIntegrationsContract } from "./http/integrations/list-integrations.js";
import { createIntegrationContract } from "./http/integrations/create-integration.js";
import { deleteIntegrationContract } from "./http/integrations/delete-integration.js";
import { listCalendarEventsContract } from "./http/calendar/list-events.js";
import { getSubscriptionContract } from "./http/billing/get-subscription.js";
import { listUsageContract } from "./http/billing/list-usage.js";
import { listWebhooksContract } from "./http/webhooks/list-webhooks.js";
import { createWebhookContract } from "./http/webhooks/create-webhook.js";
import { updateWebhookContract } from "./http/webhooks/update-webhook.js";
import { deleteWebhookContract } from "./http/webhooks/delete-webhook.js";
import { listWebhookDeliveriesContract } from "./http/webhooks/list-deliveries.js";
import { listApiKeysContract } from "./http/api-keys/list-api-keys.js";
import { createApiKeyContract } from "./http/api-keys/create-api-key.js";
import { revokeApiKeyContract } from "./http/api-keys/revoke-api-key.js";
import { listAuditLogsContract } from "./http/audit/list-audit-logs.js";
import { internalTranscribeContract } from "./http/internal-ai/transcribe.js";
import { internalDetectSpeakersContract } from "./http/internal-ai/detect-speakers.js";
import { internalAnalyzeMeetingContract } from "./http/internal-ai/analyze-meeting.js";
import { internalEnhanceNotesContract } from "./http/internal-ai/enhance-notes.js";
import { internalRagAnswerContract } from "./http/internal-ai/rag-answer.js";

export const apiContracts = {
  register: registerContract,
  login: loginContract,
  refreshToken: refreshTokenContract,
  logout: logoutContract,
  getCurrentUser: getCurrentUserContract,
  updateProfile: updateProfileContract,
  createWorkspace: createWorkspaceContract,
  listWorkspaces: listWorkspacesContract,
  getWorkspace: getWorkspaceContract,
  updateWorkspace: updateWorkspaceContract,
  deleteWorkspace: deleteWorkspaceContract,
  listWorkspaceMembers: listWorkspaceMembersContract,
  inviteWorkspaceMember: inviteWorkspaceMemberContract,
  listWorkspaceInvitations: listWorkspaceInvitationsContract,
  acceptInvitation: acceptInvitationContract,
  updateWorkspaceMember: updateWorkspaceMemberContract,
  removeWorkspaceMember: removeWorkspaceMemberContract,
  revokeWorkspaceInvitation: revokeWorkspaceInvitationContract,
  createMeeting: createMeetingContract,
  listMeetings: listMeetingsContract,
  getMeeting: getMeetingContract,
  updateMeeting: updateMeetingContract,
  deleteMeeting: deleteMeetingContract,
  processMeeting: processMeetingContract,
  getMeetingTranscript: getMeetingTranscriptContract,
  getMeetingAnalysis: getMeetingAnalysisContract,
  createRealtimeToken: createRealtimeTokenContract,
  listMeetingParticipants: listMeetingParticipantsContract,
  createNote: createNoteContract,
  listNotes: listNotesContract,
  getNote: getNoteContract,
  updateNote: updateNoteContract,
  enhanceNote: enhanceNoteContract,
  listNoteVersions: listNoteVersionsContract,
  deleteNote: deleteNoteContract,
  listActionItems: listActionItemsContract,
  updateActionItem: updateActionItemContract,
  createChatThread: createChatThreadContract,
  listChatThreads: listChatThreadsContract,
  listChatMessages: listChatMessagesContract,
  askQuestion: askQuestionContract,
  listIntegrations: listIntegrationsContract,
  createIntegration: createIntegrationContract,
  deleteIntegration: deleteIntegrationContract,
  updateIntegration: updateIntegrationContract,
  listCalendarEvents: listCalendarEventsContract,
  getSubscription: getSubscriptionContract,
  listUsage: listUsageContract,
  listWebhooks: listWebhooksContract,
  createWebhook: createWebhookContract,
  updateWebhook: updateWebhookContract,
  deleteWebhook: deleteWebhookContract,
  listWebhookDeliveries: listWebhookDeliveriesContract,
  listApiKeys: listApiKeysContract,
  createApiKey: createApiKeyContract,
  revokeApiKey: revokeApiKeyContract,
  listAuditLogs: listAuditLogsContract,
  internalTranscribe: internalTranscribeContract,
  internalDetectSpeakers: internalDetectSpeakersContract,
  internalAnalyzeMeeting: internalAnalyzeMeetingContract,
  internalEnhanceNotes: internalEnhanceNotesContract,
  internalRagAnswer: internalRagAnswerContract,
} as const;
