/**
 * TOC-Driven Heading & Card Reader
 * For nyctrance.github.io workshop outlines and notes (`pagination: true`)
 *
 * - Vertical scrolling (↑, ↓, Space, Shift+Space) stays 100% native.
 * - Discrete section jumping uses horizontal arrows (→, ←), vim keys (j, k), and brackets (], [).
 * - Highlights the active `.hcard` as you scroll or jump.
 */

(function () {
  'use strict';

  function initTOCReader() {
    const container = document.querySelector('[data-pagination="true"]');
    if (!container) return;

    const cards = Array.from(document.querySelectorAll('.md-typeset .hcard'));

    function getTOCLinks() {
      const allLinks = Array.from(document.querySelectorAll('.md-nav--secondary a.md-nav__link[href^="#"]'));
      return allLinks.filter(link => {
        const href = link.getAttribute('href');
        return Boolean(href && href.length > 1);
      });
    }

    function getActiveIndex(tocLinks) {
      if (tocLinks.length === 0) return 0;

      const header = document.querySelector('.md-header');
      const headerThreshold = (header ? header.getBoundingClientRect().bottom : 56) + 16;

      let activeIdx = 0;
      for (let i = 0; i < tocLinks.length; i++) {
        const targetId = tocLinks[i].getAttribute('href').substring(1);
        const targetElem = document.getElementById(targetId);
        if (targetElem) {
          const rect = targetElem.getBoundingClientRect();
          if (rect.top <= headerThreshold) {
            activeIdx = i;
          } else {
            break;
          }
        }
      }
      return activeIdx;
    }

    function syncCardHighlight(targetElem) {
      if (!targetElem) return;
      const parentCard = targetElem.closest('.hcard');
      cards.forEach(card => {
        card.classList.toggle('is-current-card', card === parentCard);
      });
    }

    function navigateToIndex(index, tocLinks) {
      if (index < 0 || index >= tocLinks.length) return;
      const targetLink = tocLinks[index];
      const targetId = targetLink.getAttribute('href').substring(1);
      const targetElem = document.getElementById(targetId);

      syncCardHighlight(targetElem);

      if (targetElem) {
        targetElem.scrollIntoView({ behavior: 'smooth', block: 'start' });
        history.replaceState(null, '', '#' + targetId);
      } else {
        targetLink.click();
      }
    }

    let scrollDebounce = null;
    function onScroll() {
      if (scrollDebounce) return;
      scrollDebounce = setTimeout(() => {
        scrollDebounce = null;
        const tocLinks = getTOCLinks();
        if (tocLinks.length === 0) return;
        const activeIdx = getActiveIndex(tocLinks);
        const targetId = tocLinks[activeIdx].getAttribute('href').substring(1);
        const targetElem = document.getElementById(targetId);
        if (targetElem) {
          syncCardHighlight(targetElem);
        }
      }, 50);
    }
    window.addEventListener('scroll', onScroll, { passive: true });

    const initialLinks = getTOCLinks();
    if (initialLinks.length > 0) {
      const initialIdx = getActiveIndex(initialLinks);
      const targetId = initialLinks[initialIdx].getAttribute('href').substring(1);
      syncCardHighlight(document.getElementById(targetId));
    }

    function onKeyDown(e) {
      const target = e.target;
      const tag = target ? target.tagName.toLowerCase() : '';
      if (['input', 'textarea', 'select'].includes(tag) || (target && target.isContentEditable)) {
        return;
      }

      if (document.querySelector('.md-search__input:focus')) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const tocLinks = getTOCLinks();
      if (tocLinks.length === 0) return;

      const currentIdx = getActiveIndex(tocLinks);

      if (e.key === 'ArrowRight' || e.key === 'j' || e.key === ']') {
        if (currentIdx < tocLinks.length - 1) {
          e.preventDefault();
          navigateToIndex(currentIdx + 1, tocLinks);
        }
        return;
      }

      if (e.key === 'ArrowLeft' || e.key === 'k' || e.key === '[') {
        if (currentIdx > 0) {
          e.preventDefault();
          navigateToIndex(currentIdx - 1, tocLinks);
        }
      }
    }

    window.removeEventListener('keydown', onKeyDown);
    window.addEventListener('keydown', onKeyDown);
  }

  function initPostCardClicks() {
    const postCards = document.querySelectorAll('.md-post.md-post--excerpt');
    postCards.forEach(card => {
      if (card.dataset.hasCardClick) return;
      card.dataset.hasCardClick = 'true';
      card.addEventListener('click', (e) => {
        if (e.target.closest('a, button, input, select, textarea')) return;
        const link = card.querySelector('.md-post__action a, h2 a.toclink, h2 a');
        if (link && link.href) {
          link.click();
        }
      });
    });
  }

  function init() {
    initTOCReader();
    initPostCardClicks();
  }

  if (typeof document$ !== 'undefined') {
    document$.subscribe(init);
  } else if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
