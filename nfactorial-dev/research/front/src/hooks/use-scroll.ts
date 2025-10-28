'use client';
import { Message } from '@/components/messages/message';
import React from 'react';
import { useState, useEffect, useRef } from 'react';

interface useScrollProps {
  messages: Message[];
}

export function useScroll<T extends HTMLElement>({ messages }: useScrollProps) {
  const scrollAreaRef = React.useRef<HTMLDivElement>(null);

  if (scrollAreaRef.current) {
    const scrollContainer = scrollAreaRef.current.querySelector(
      '[data-radix-scroll-area-viewport]'
    );
    if (scrollContainer) {
      scrollContainer.scrollTo({
        top: scrollContainer.scrollHeight,
        behavior: 'smooth',
      });
    }
  }

  return scrollAreaRef;
}
