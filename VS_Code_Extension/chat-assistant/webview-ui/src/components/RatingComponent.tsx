import React, { useState } from 'react';

interface RatingComponentProps {
  messageId: string;
  onRate: (messageId: string, rating: number) => void;
}

export const RatingComponent: React.FC<RatingComponentProps> = ({ messageId, onRate }) => {
  const [rated, setRated] = useState(false);

  const handleRate = (rating: number) => {
    if (!rated) {
      onRate(messageId, rating);
      setRated(true);
    }
  };

  return (
    <div className="rating-component">
      <button 
        onClick={() => handleRate(5)} 
        disabled={rated}
        className={rated ? 'rated' : ''}
      >
        👍
      </button>
      <button 
        onClick={() => handleRate(1)} 
        disabled={rated}
        className={rated ? 'rated' : ''}
      >
        👎
      </button>
    </div>
  );
};
export default RatingComponent;