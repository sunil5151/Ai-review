import React from 'react';

interface FileInfo {
  name: string;
  type: string;
  size: number;
  language: string;
}

interface FileAttachmentProps {
  filePath: string;
  content: string;
  fileInfo: FileInfo;
}

export const FileAttachment: React.FC<FileAttachmentProps> = ({ filePath, content, fileInfo }) => {
  // Format file size
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  // Truncate content if it's too long
  const truncateContent = (text: string, maxLines = 10): string => {
    const lines = text.split('\n');
    if (lines.length <= maxLines) return text;
    
    return [...lines.slice(0, maxLines), '...'].join('\n');
  };

  return (
    <div className="file-attachment">
      <div className="file-header">
        <span className="file-icon">📄</span>
        <span className="file-name">{fileInfo.name}</span>
        <span className="file-type">({fileInfo.type})</span>
        <span className="file-size">{formatFileSize(fileInfo.size)}</span>
      </div>
      <div className="file-content">
        <pre>
          <code className={`language-${fileInfo.language}`}>
            {truncateContent(content)}
          </code>
        </pre>
      </div>
    </div>
  );
};