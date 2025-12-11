import { useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import Navigation from "@/shared/components/Navigation";
import { Button } from "@/shared/components/ui/button";
import ChatWindow from "@/features/chat/components/ChatWindow";
import useChat from "@/features/chat/hooks/useChat";
import HistoryList from "@/features/history/components/HistoryList";
import { useChatHistory } from "@/features/history/hooks/useChatHistory";

const Chat = () => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const { history } = useChatHistory();
  const { messages, input, setInput, sendMessage, started, showTitle, heroVisible, chatScrollRef, isSending } = useChat();
  const [flashcardData, setFlashcardData] = useState<Array<{ title: string; subtitle: string }> | null>(null);
  const [prescriptionData, setPrescriptionData] = useState<Array<string> | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const FORCE_LOADING = false; // Set to true only when you want to freeze skeleton mode
  const progress = 48;

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    if (FORCE_LOADING) return; // remain in skeleton mode
    const t = setTimeout(() => {
      setFlashcardData([
        { title: "Breathing cadence", subtitle: "Rhythmic inhale/exhale" },
        { title: "Mobility flow", subtitle: "5-minute reset" },
        { title: "Hydration reminder", subtitle: "Sip 10 oz now" },
      ]);
      setPrescriptionData(["5 min box breathing", "Shoulder circles x 2 sets", "10 oz water now"]);
      setIsLoading(false);
    }, 1500);
    return () => clearTimeout(t);
  }, [FORCE_LOADING]);

  return (
    <div className="min-h-screen bg-background">
      <Navigation />

      <main className="mx-auto px-2 sm:px-4 md:px-6 py-8">
        <div className="w-full">
          <div className="grid gap-6 lg:grid-cols-5">
            <div className="col-span-1 space-y-3 pl-2">
              <HistoryList entries={history} className="h-full" />
            </div>

            <div className="lg:col-span-3 space-y-6">
              <ChatWindow
                messages={messages}
                input={input}
                onInputChange={setInput}
                onSend={sendMessage}
                started={started}
                showTitle={showTitle}
                heroVisible={heroVisible}
                chatScrollRef={chatScrollRef}
                inputRef={inputRef}
                isSending={isSending}
              />
            </div>

            <div className="col-span-1 flex flex-col space-y-4">
              <div className="card-premium p-4">
                <h3 className="font-heading font-semibold mb-2">Progress</h3>
                <div className="w-full h-3 rounded-[8px] bg-muted/40 overflow-hidden">
                  <div className="h-full bg-accent" style={{ width: `${progress}%`, transition: "width 0.3s ease" }} />
                </div>
                <p className="mt-2 text-sm text-muted-foreground">{progress}% of today’s plan</p>
              </div>

              <div className="card-premium p-4 space-y-3">
                <h3 className="font-heading font-semibold">Flash Cards</h3>
                {isLoading || !flashcardData ? (
                  <div className="space-y-3">
                    {[1, 2, 3].map((s) => (
                      <div key={s} className="p-4 rounded-xl bg-muted/40 cursor-default select-none pointer-events-none">
                        <div className="skeleton-shimmer h-4 w-3/4 rounded-md mb-3" />
                        <div className="skeleton-shimmer h-3 w-1/2 rounded-md" />
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="space-y-2 text-sm">
                    {flashcardData.map((item) => (
                      <div key={item.title} className="p-3 rounded-lg bg-muted/40">
                        <p className="font-medium">{item.title}</p>
                        <p className="text-sm text-muted-foreground">{item.subtitle}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="card-premium p-4 space-y-3">
                <h3 className="font-heading font-semibold">Prescription</h3>
                {isLoading || !prescriptionData ? (
                  <div className="space-y-3">
                    {[1, 2, 3, 4].map((s) => (
                      <div key={s} className="skeleton-shimmer h-3 w-full rounded-md" />
                    ))}
                    <div className="pt-2">
                      <div className="skeleton-shimmer w-10 h-10 rounded-full mx-auto flex items-center justify-center cursor-default pointer-events-none" />
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="space-y-2 text-sm text-muted-foreground">
                      {prescriptionData.map((line) => (
                        <p key={line}>• {line}</p>
                      ))}
                    </div>
                    <div className="pt-2 flex justify-center">
                      <Button variant="outline" size="icon" className="rounded-full w-11 h-11 cursor-default" disabled>
                        <Send className="w-4 h-4" />
                      </Button>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>

          <div className="lg:hidden space-y-4">
            <HistoryList entries={history} />

            <div className="card-premium p-4 space-y-3">
              <h3 className="font-heading font-semibold">Progress</h3>
              <div className="w-full h-3 rounded-[8px] bg-muted/40 overflow-hidden">
                <div className="h-full bg-accent" style={{ width: `${progress}%`, transition: "width 0.3s ease" }} />
              </div>
              <p className="text-sm text-muted-foreground">{progress}% of today’s plan</p>
            </div>

            <div className="space-y-3">
              <div className="card-premium p-4 space-y-3">
                <h3 className="font-heading font-semibold">Flash Cards</h3>
                <div className="flex gap-3 overflow-x-auto pb-1">
                  {isLoading || !flashcardData
                    ? [1, 2, 3].map((s) => (
                        <div
                          key={s}
                          className="min-w-[220px] p-4 rounded-[16px] bg-muted/40 cursor-default select-none pointer-events-none space-y-3"
                        >
                          <div className="skeleton-shimmer h-4 w-3/4 rounded-md" />
                          <div className="skeleton-shimmer h-3 w-1/2 rounded-md" />
                        </div>
                      ))
                    : flashcardData.map((item) => (
                        <div key={item.title} className="min-w-[220px] p-3 rounded-[16px] bg-muted/40 space-y-1">
                          <p className="font-medium">{item.title}</p>
                          <p className="text-sm text-muted-foreground">{item.subtitle}</p>
                        </div>
                      ))}
                </div>
              </div>

              <div className="card-premium p-4 space-y-3">
                <h3 className="font-heading font-semibold">Prescription</h3>
                {isLoading || !prescriptionData ? (
                  <div className="space-y-3">
                    {[1, 2, 3, 4].map((s) => (
                      <div key={s} className="skeleton-shimmer h-3 w-full rounded-md" />
                    ))}
                    <div className="pt-2">
                      <div className="skeleton-shimmer w-10 h-10 rounded-full mx-auto flex items-center justify-center cursor-default pointer-events-none" />
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="space-y-2 text-sm text-muted-foreground">
                      {prescriptionData.map((line) => (
                        <p key={line}>• {line}</p>
                      ))}
                    </div>
                    <div className="pt-2 flex justify-center">
                      <Button variant="outline" size="icon" className="rounded-full w-11 h-11 cursor-default" disabled>
                        <Send className="w-4 h-4" />
                      </Button>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Chat;
