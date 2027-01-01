import { useEffect } from "react";
import ChatWindow from "@/features/chat/components/ChatWindow";

import PrescriptionLoadingOverlay from "@/features/chat/components/prescription/PrescriptionLoadingOverlay";
import PrescriptionOverlay from "@/features/chat/components/prescription/PrescriptionOverlay";
import useChat from "@/features/chat/hooks/useChat";
import { useChatHistory } from "@/features/history/hooks/useChatHistory";
import SessionShell from "@/layouts/SessionShell";

const Chat = () => {
  const {
    messages,
    input,
    setInput,
    sendMessage,
    sendAnswer,
    started,
    showTitle,
    heroVisible,
    questionnaire,
    prescriptionPreview,
    isPrescriptionOpen,
    isPrescriptionPreparing,
    handlePrescriptionOpenChange,
    chatScrollRef,
    inputRef,
    isSending,
    stopGenerating,
    retryLastFailedMessage,
    hasFailedMessageToRetry,
    regenerateLastResponse,
    canRegenerate,
    editLastUserMessage,
    canEditLastUserMessage,
    isEditingLastUserMessage,
    cancelEditLastUserMessage,
    sessionId,
    historyVersion,
    selectedCase,
    startNewSession,
    loadSession,
    retryLoadSession,
    hasFailedSessionLoad,
  } = useChat();

  const {
    history,
    isLoading: isHistoryLoading,
    error: historyError,
    reload: reloadHistory,
    renameSession,
    setSessionPinned,
    deleteSession,
  } = useChatHistory(historyVersion);

  useEffect(() => {
    inputRef.current?.focus();
  }, [inputRef]);

  const sessionContext = {
    isLoading: isSending && started,
    prescriptionPreview,
    onOpenPrescription: () => handlePrescriptionOpenChange(true),
  };

  return (
    <SessionShell
      variant="interview"
      entries={history}
      context={sessionContext}
      onNewChat={startNewSession}
      onSelectSession={loadSession}
      onRenameSession={renameSession}
      onTogglePinSession={setSessionPinned}
      onDeleteSession={async (targetSessionId) => {
        await deleteSession(targetSessionId);
        if (targetSessionId === sessionId) {
          startNewSession();
        }
      }}
      activeSessionId={sessionId}
      historyLoading={isHistoryLoading}
      historyError={historyError}
      onRetryHistory={() => {
        reloadHistory();
        if (hasFailedSessionLoad) {
          retryLoadSession();
        }
      }}
    >
      <>
        <ChatWindow
          messages={messages}
          input={input}
          onInputChange={setInput}
          onSend={sendMessage}
          started={started}
          showTitle={showTitle}
          heroVisible={heroVisible}
          caseType={selectedCase}
          questionnaire={questionnaire}
          onAnswer={sendAnswer}
          chatScrollRef={chatScrollRef}
          inputRef={inputRef}
          isSending={isSending}
          onStop={stopGenerating}
          onRetry={retryLastFailedMessage}
          canRetry={hasFailedMessageToRetry}
          onRegenerate={regenerateLastResponse}
          canRegenerate={canRegenerate}
          onEditLast={editLastUserMessage}
          canEditLast={canEditLastUserMessage}
          isEditingLast={isEditingLastUserMessage}
          onCancelEdit={cancelEditLastUserMessage}
          prescriptionPreview={prescriptionPreview}
          isPrescriptionPreparing={isPrescriptionPreparing}
          onOpenPrescription={() => handlePrescriptionOpenChange(true)}
        />
        <PrescriptionLoadingOverlay open={isPrescriptionPreparing} />
        <PrescriptionOverlay
          open={isPrescriptionOpen}
          onOpenChange={handlePrescriptionOpenChange}
          preview={prescriptionPreview}
          onRestartAssessment={startNewSession}
        />
      </>
    </SessionShell>
  );
};

export default Chat;
