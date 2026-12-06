
import { useEffect, useRef, useState } from "react";

function QuestionSpeaker({ text, disabled = false }) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [error, setError] = useState("");

  const utteranceRef = useRef(null);

  const isSupported =
    typeof window !== "undefined" &&
    "speechSynthesis" in window &&
    "SpeechSynthesisUtterance" in window;

  const stopSpeaking = () => {
    if (!isSupported) return;

    if (utteranceRef.current) {
      utteranceRef.current.onstart = null;
      utteranceRef.current.onend = null;
      utteranceRef.current.onerror = null;
      utteranceRef.current = null;
    }

    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  };

  const speakQuestion = () => {
    if (!isSupported || !text?.trim() || disabled) return;

    stopSpeaking();
    setError("");

    const utterance = new window.SpeechSynthesisUtterance(text);

    utterance.lang = "en-IN";
    utterance.rate = 0.95;
    utterance.pitch = 1;
    utterance.volume = 1;

    utterance.onstart = () => {
      if (utteranceRef.current === utterance) {
        setIsSpeaking(true);
      }
    };

    utterance.onend = () => {
      if (utteranceRef.current === utterance) {
        utteranceRef.current = null;
        setIsSpeaking(false);
      }
    };

    utterance.onerror = (event) => {
      if (utteranceRef.current === utterance) {
        utteranceRef.current = null;
        setIsSpeaking(false);

        if (
          event.error !== "canceled" &&
          event.error !== "interrupted"
        ) {
          setError("Unable to play the question audio.");
        }
      }
    };

    utteranceRef.current = utterance;
    setIsSpeaking(true);

    window.speechSynthesis.speak(utterance);
  };

  // Stop speech when the question changes or component unmounts.
  useEffect(() => {
    return () => {
      if (!isSupported || !utteranceRef.current) return;

      utteranceRef.current.onstart = null;
      utteranceRef.current.onend = null;
      utteranceRef.current.onerror = null;
      utteranceRef.current = null;

      window.speechSynthesis.cancel();
    };
  }, [text, isSupported]);

  return (
    <div
      style={{
        padding: "16px",
        borderRadius: "12px",
        border: "1px solid #d1d5db",
        marginTop: "16px",
        width: "100%",
        boxSizing: "border-box",
      }}
    >
      <h3>AI Interviewer Voice</h3>

      <p aria-live="polite">
        {isSpeaking ? "🔊 AI is speaking..." : "🎤 Ready to speak"}
      </p>

      {!isSupported && (
        <p>Text-to-speech is not supported in this browser.</p>
      )}

      {error && <p style={{ color: "red" }}>{error}</p>}

      <div style={{ display: "flex", gap: "10px" }}>
        <button
          type="button"
          onClick={speakQuestion}
          disabled={!isSupported || !text?.trim() || disabled}
        >
          {isSpeaking ? "Repeat Question" : "Speak Question"}
        </button>

        <button
          type="button"
          onClick={stopSpeaking}
          disabled={!isSpeaking}
        >
          Stop Voice
        </button>
      </div>
    </div>
  );
}

export default QuestionSpeaker;
