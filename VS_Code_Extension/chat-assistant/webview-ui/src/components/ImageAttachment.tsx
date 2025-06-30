import React from 'react';

interface ImageAttachmentProps {
  src: string;
  alt?: string;
}

export const ImageAttachment: React.FC<ImageAttachmentProps> = ({ src, alt = 'Attached image' }) => {
  return (
    <div className="image-attachment">
      <img src={src} alt={alt} />
    </div>
  );
};