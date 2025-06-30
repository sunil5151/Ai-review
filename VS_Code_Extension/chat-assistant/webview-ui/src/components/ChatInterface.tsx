import React, { useState, useEffect, useRef } from 'react';
import { MessageInput } from './MessageInput';
import { FileAttachment } from './FileAttachment';
import { useVSCodeAPI } from '../hooks/useVSCodeAPI';
import { MarkdownRenderer } from './MarkdownRenderer';
import { RatingComponent } from './RatingComponent';
import { ImageAttachment } from './ImageAttachment';

interface Message {
  id: string;
  text: string;
  sender: 'user' | 'bot';
  timestamp: Date;
  imageData?: string;
}

interface FileAttachmentData {
  filePath: string;
  content: string;
  fileInfo: {
    name: string;
    type: string;
    size: number;
    language: string;
  };
}

export const ChatInterface: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '0',
      text: 'Chat started...',
      sender: 'bot',
      timestamp: new Date()
    }
  ]);
  const [fileAttachments, setFileAttachments] = useState<Record<string, FileAttachmentData>>({});
  const [workspaceInfo, setWorkspaceInfo] = useState<{folders: {name: string, path: string}[]} | null>(null);
  const [fileErrors, setFileErrors] = useState<string[]>([]);
  const vscode = useVSCodeAPI();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Add message listener for extension communication
  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      const message = event.data;
      
      if (message.command === 'receiveMessage') {
        addMessage(message.text, 'bot');
      } else if (message.command === 'fileAttachment') {
        setFileAttachments(prev => ({
          ...prev,
          [message.filePath]: {
            filePath: message.filePath,
            content: message.content,
            fileInfo: message.fileInfo
          }
        }));
      } else if (message.command === 'fileAccessError') {
        setFileErrors(prev => [...prev, message.error]);
      } else if (message.command === 'workspaceInfo') {
        setWorkspaceInfo(message.workspaceInfo);
      }
    };

    window.addEventListener('message', handleMessage);
    
    return () => {
      window.removeEventListener('message', handleMessage);
    };
  }, []);

  const addMessage = (text: string, sender: 'user' | 'bot') => {
    const newMessage = {
      id: Date.now().toString(),
      text,
      sender,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, newMessage]);
  };

  const handleSendMessage = (text: string) => {
    // Add user message to chat
    addMessage(text, 'user');
    
    // Send message to extension
    vscode.postMessage({
      command: 'sendMessage',
      text
    });
  };

  const handleImageAttach = (imageData: string) => {
    const newMessage: Message = {
      id: Date.now().toString(),
      text: 'Image attachment',
      sender: 'user',
      timestamp: new Date(),
      imageData
    };
    
    setMessages(prev => [...prev, newMessage]);
    
    // Send message to extension
    vscode.postMessage({
      command: 'sendMessage',
      text: 'Image attachment',
      imageData
    });
  };

  // Add this function to handle ratings
  const handleRating = (messageId: string, rating: number) => {
    console.log(`Message ${messageId} rated: ${rating}`);
    // You can implement actual rating functionality here
  };
  
  return (
    <div className="chat-container">
      {workspaceInfo && (
        <div className="workspace-info">
          <h3>Current Workspace:</h3>
          <ul>
            {workspaceInfo.folders.map((folder, index) => (
              <li key={index}>{folder.name}: {folder.path}</li>
            ))}
          </ul>
        </div>
      )}
      
      {/* Display file errors if any */}
      {fileErrors.length > 0 && (
        <div className="file-errors">
          <h4>File Access Errors:</h4>
          <ul>
            {fileErrors.map((error, index) => (
              <li key={index} style={{ color: 'red' }}>{error}</li>
            ))}
          </ul>
        </div>
      )}
      
      <div className="messages" id="messages">
        {messages.map(message => (
          <div
            key={message.id}
            className={`message ${message.sender === 'user' ? 'user-message' : 'bot-message'}`}
          >
            <span className="message-prefix">
              {message.sender === 'user' ? '👤 ' : '🤖 '}
            </span>
            {message.imageData ? (
              <ImageAttachment src={message.imageData} />
            ) : message.sender === 'bot' ? (
              <>
                <MarkdownRenderer content={message.text} />
                <RatingComponent messageId={message.id} onRate={handleRating} />
              </>
            ) : (
              message.text
            )}
          </div>
        ))}
        
        {/* Render file attachments */}
        {Object.values(fileAttachments).map(attachment => (
          <FileAttachment
            key={attachment.filePath}
            filePath={attachment.filePath}
            content={attachment.content}
            fileInfo={attachment.fileInfo}
          />
        ))}
        <div ref={messagesEndRef} />
      </div>
      
      <MessageInput onSendMessage={handleSendMessage} onImageAttach={handleImageAttach} />
    </div>
  );
};