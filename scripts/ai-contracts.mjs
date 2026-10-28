import { readFileSync } from "node:fs";
import * as contracts from "../packages/api-contract/dist/index.js";

const schemas = {
  job: contracts.meetingProcessingJobSchema,
  artifact: contracts.meetingProcessingArtifactSchema,
  result: contracts.meetingJobResultEventSchema,
  analysisRequest: contracts.internalMeetingAnalysisBodySchema,
  analysisResponse: contracts.internalMeetingAnalysisResponseSchema,
  enhanceRequest: contracts.internalEnhanceNotesBodySchema,
  enhanceResponse: contracts.internalEnhancedNotesResponseSchema,
  ragRequest: contracts.internalRagQuestionBodySchema,
  ragResponse: contracts.internalRagAnswerResponseSchema,
  transcript: contracts.internalTranscriptionResponseSchema,
  speakers: contracts.internalSpeakerDetectionResponseSchema,
  wsClient: contracts.transcriptionWsClientMessageSchema,
  wsServer: contracts.transcriptionWsServerMessageSchema,
};

const { schema, value } = JSON.parse(readFileSync(0, "utf8"));
if (!(schema in schemas)) throw new Error(`Unknown AI contract: ${schema}`);
const result = schemas[schema].safeParse(value);
process.stdout.write(JSON.stringify(result.success
  ? { success: true, data: result.data }
  : { success: false, issues: result.error.issues }));
if (!result.success) process.exitCode = 1;
