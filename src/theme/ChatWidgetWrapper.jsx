import React from 'react';
import ChatWidget from '../components/ChatWidget/ChatWidget';
import config from '../config';

// Wrapper component for easy Docusaurus integration
// This can be used in Docusaurus theme components
const ChatWidgetWrapper = () => {
  // Get RAG backend URL from configuration
  const ragBackendUrl = config.RAG_BACKEND_URL;

  // Show the chat widget even if backend URL is not configured to ensure it appears on the site
  // The chat widget itself will handle the missing backend URL case
  return (
    <ChatWidget
      ragBackendUrl={ragBackendUrl}
    />
  );
};

export default ChatWidgetWrapper;