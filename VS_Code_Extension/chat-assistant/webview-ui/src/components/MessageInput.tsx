import React, { useState, useRef, useEffect } from 'react';
import { useVSCodeAPI } from '../hooks/useVSCodeAPI';

// Declare global window interface for VSCode webview
declare global {
  interface Window {
    addEventListener(type: string, listener: EventListenerOrEventListenerObject): void;
    removeEventListener(type: string, listener: EventListenerOrEventListenerObject): void;
  }
}

// Remove the HTMLInputElement interface extension - it's causing the conflict
// The built-in HTMLInputElement already has these properties

interface MessageInputProps {
  onSendMessage: (message: string) => void;
  onImageAttach: (imageData: string) => void; // Add this prop
}

export const MessageInput: React.FC<MessageInputProps> = ({ onSendMessage, onImageAttach }) => {
  const [message, setMessage] = useState('');
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [cursorPosition, setCursorPosition] = useState(0);
  const [mentionStartIndex, setMentionStartIndex] = useState(-1);
  const [mentionStatus, setMentionStatus] = useState<'none' | 'typing' | 'found' | 'not-found'>('none');
  
  // Use the standard React ref type without custom interface
  const inputRef = useRef<HTMLInputElement>(null);
  const vscode = useVSCodeAPI();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const target = e.target;
    const newValue = target.value;
    setMessage(newValue);
    
    // Get cursor position - add null check
    const cursorPos = target.selectionStart ?? 0;
    setCursorPosition(cursorPos);
    
    // Check if we're typing a file mention
    const textBeforeCursor = newValue.substring(0, cursorPos);
    const atIndex = textBeforeCursor.lastIndexOf('@');
    
    if (atIndex !== -1 && !textBeforeCursor.substring(atIndex).includes(' ')) {
      setMentionStartIndex(atIndex);
      const partial = textBeforeCursor.substring(atIndex + 1);
      setMentionStatus('typing');
      
      // Request file suggestions from extension
      vscode.postMessage({
        command: 'getFileSuggestions',
        partial
      });
    } else {
      setShowSuggestions(false);
      setMentionStartIndex(-1);
      setMentionStatus('none');
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    if (mentionStartIndex !== -1) {
      // Replace the partial mention with the full file path
      const before = message.substring(0, mentionStartIndex + 1); // Include the @
      const after = message.substring(cursorPosition);
      const newMessage = before + suggestion + after;
      
      setMessage(newMessage);
      setShowSuggestions(false);
      
      // Focus back on input and place cursor after the inserted suggestion
      if (inputRef.current) {
        inputRef.current.focus();
        const newCursorPos = mentionStartIndex + 1 + suggestion.length;
        setTimeout(() => {
          if (inputRef.current) {
            inputRef.current.setSelectionRange(newCursorPos, newCursorPos);
          }
        }, 0);
      }
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (showSuggestions && suggestions.length > 0) {
        // Select the first suggestion on Enter if suggestions are shown
        handleSuggestionClick(suggestions[0]);
      } else if (message.trim()) {
        onSendMessage(message);
        setMessage('');
      }
    } else if (e.key === 'Escape') {
      setShowSuggestions(false);
    } else if (showSuggestions) {
      if (e.key === 'ArrowDown') {
        // Handle keyboard navigation of suggestions
        e.preventDefault();
        // Implement selection logic here
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        // Implement selection logic here
      }
    }
  };

  const handleSendClick = () => {
    if (message.trim()) {
      onSendMessage(message);
      setMessage('');
    }
  };

  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      const message = event.data;
      if (message.command === 'fileSuggestions') {
        setSuggestions(message.suggestions);
        setShowSuggestions(message.suggestions.length > 0);
        setMentionStatus(message.suggestions.length > 0 ? 'found' : 'not-found');
      }
    };

    if (typeof window !== 'undefined') {
      window.addEventListener('message', handleMessage);
      return () => window.removeEventListener('message', handleMessage);
    }
  }, []);

  const handleImageClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onload = (event) => {
        if (event.target?.result) {
          onImageAttach(event.target.result as string);
        }
      };
      reader.readAsDataURL(file);
    }
  };

  return (
    <div className="input-container" style={{ display: 'flex' }}>
      <input
        type="file"
        accept="image/*"
        style={{ display: 'none' }}
        ref={fileInputRef}
        onChange={handleFileChange}
      />
      <button 
        className="image-button" 
        onClick={handleImageClick}
        title="Attach Image"
        style={{
          marginRight: '10px',
          padding: '8px',
          backgroundColor: 'var(--vscode-button-background)',
          color: 'var(--vscode-button-foreground)',
          border: 'none',
          borderRadius: '4px',
          cursor: 'pointer'
        }}
      >
        📷
      </button>
      <div className="input-wrapper" style={{ flex: 1, position: 'relative' }}>
        <input
          ref={inputRef}
          type="text"
          id="message-input"
          value={message}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          placeholder="Type your message... Use @ to mention files"
          style={{
            flex: 1,
            padding: '8px',
            border: '1px solid var(--vscode-input-border)',
            backgroundColor: 'var(--vscode-input-background)',
            color: 'var(--vscode-input-foreground)',
            borderRadius: '4px',
            width: '100%',
            borderColor: mentionStatus === 'not-found' ? 'var(--vscode-errorForeground)' : 
                        mentionStatus === 'found' ? 'var(--vscode-terminal-ansiGreen)' : 
                        'var(--vscode-input-border)'
          }}
        />
        {showSuggestions && (
          <div className="suggestions-dropdown">
            {suggestions.map((suggestion, index) => (
              <div
                key={index}
                className="suggestion-item"
                onClick={() => handleSuggestionClick(suggestion)}
              >
                {suggestion}
              </div>
            ))}
          </div>
        )}
      </div>
      <button
        id="send-button"
        onClick={handleSendClick}
        style={{
          marginLeft: '10px',
          padding: '8px 16px',
          backgroundColor: 'var(--vscode-button-background)',
          color: 'var(--vscode-button-foreground)',
          border: 'none',
          borderRadius: '4px',
          cursor: 'pointer'
        }}
      >
        Send
      </button>
    </div>
  );
};