import type { ChangeEvent, KeyboardEvent, RefObject } from "react";

type InputBarProps = {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  inputRef?: RefObject<HTMLInputElement>;
  disabled?: boolean;
};

const InputBar = ({ value, onChange, onSend, inputRef, disabled }: InputBarProps) => {
  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSend();
    }
  };

  const handleChange = (event: ChangeEvent<HTMLInputElement>) => onChange(event.target.value);

  return (
    <div className="hero-input-shell w-full h-full flex items-center px-5">
      <button type="button" aria-label="Attach" className="hero-icon-btn mr-[10px]">
        📎
      </button>
      <input
        ref={inputRef}
        value={value}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder="How can I help you today, Friend?"
        className="flex-1 h-full bg-transparent border-0 text-[18px] text-white placeholder:text-white/75 focus-visible:outline-none focus-visible:ring-0"
        style={{ paddingLeft: "20px", paddingRight: "20px" }}
        disabled={disabled}
      />
      <div className="flex items-center gap-[10px] ml-[10px] text-white/85">
        <button type="button" aria-label="Mic" className="hero-icon-btn" disabled={disabled}>
          🎤
        </button>
        <button type="button" aria-label="Send" className="hero-icon-btn" onClick={onSend} disabled={disabled}>
          ➤
        </button>
      </div>
    </div>
  );
};

export default InputBar;
