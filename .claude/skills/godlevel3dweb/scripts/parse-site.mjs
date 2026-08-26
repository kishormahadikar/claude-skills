#!/usr/bin/env node
/**
 * parse-site.mjs
 * Cheerio-based HTML parser. Takes a URL as CLI arg, fetches the page,
 * and outputs structured JSON to stdout for use by the godlevel3dweb skill.
 */

import { load } from 'cheerio';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function resolveUrl(href, base) {
  if (!href) return null;
  href = href.trim();
  if (!href || href.startsWith('#') || href.startsWith('javascript:') || href.startsWith('mailto:')) return null;
  try {
    return new URL(href, base).href;
  } catch {
    return null;
  }
}

function cleanText(str) {
  return (str || '').replace(/\s+/g, ' ').trim();
}

const CTA_RE = /get started|sign up|try|buy|contact|subscribe|start|join|book|schedule|request|download|learn more|see demo|free trial/i;

// ---------------------------------------------------------------------------
// Argument & URL validation
// ---------------------------------------------------------------------------

const rawArg = process.argv[2];

if (!rawArg) {
  process.stderr.write('Usage: node parse-site.mjs <url>\n');
  process.exit(1);
}

let urlStr = rawArg.trim();
// Prepend https:// if no protocol
if (!/^https?:\/\//i.test(urlStr)) {
  urlStr = 'https://' + urlStr;
}

let parsedUrl;
try {
  parsedUrl = new URL(urlStr);
} catch (err) {
  process.stderr.write(`Invalid URL: ${err.message}\n`);
  process.exit(1);
}

const baseUrl = parsedUrl.origin; // e.g. https://example.com

// ---------------------------------------------------------------------------
// Fetch
// ---------------------------------------------------------------------------

let html;
try {
  const res = await fetch(parsedUrl.href, {
    headers: {
      'User-Agent':
        'Mozilla/5.0 (compatible; GodLevel3DWebBot/1.0; +https://github.com/anthropics/claude)',
      Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    },
    redirect: 'follow',
  });

  if (!res.ok) {
    process.stderr.write(JSON.stringify({ error: `HTTP ${res.status}: ${res.statusText}` }) + '\n');
    process.exit(1);
  }

  html = await res.text();
} catch (err) {
  process.stderr.write(JSON.stringify({ error: err.message }) + '\n');
  process.exit(1);
}

// ---------------------------------------------------------------------------
// Parse
// ---------------------------------------------------------------------------

const $ = load(html);

// ---------------------------------------------------------------------------
// Meta
// ---------------------------------------------------------------------------

const title = cleanText($('title').first().text());
const description =
  cleanText($('meta[name="description"]').attr('content') || '') ||
  cleanText($('meta[property="og:description"]').attr('content') || '');
const ogImage = $('meta[property="og:image"]').attr('content') || null;

let favicon =
  $('link[rel="icon"]').attr('href') ||
  $('link[rel="shortcut icon"]').attr('href') ||
  $('link[rel="apple-touch-icon"]').attr('href') ||
  '/favicon.ico';
favicon = resolveUrl(favicon, baseUrl) || favicon;

const ogTags = {};
$('meta[property^="og:"]').each((_, el) => {
  const prop = $(el).attr('property');
  const content = $(el).attr('content');
  if (prop && content) ogTags[prop] = content;
});

const meta = { title, description, ogImage, favicon, ogTags };

// ---------------------------------------------------------------------------
// Nav
// ---------------------------------------------------------------------------

const navLinks = [];
const navSeen = new Set();

$('nav a, header a').each((_, el) => {
  const label = cleanText($(el).text());
  const href = resolveUrl($(el).attr('href'), baseUrl);
  if (!label || label.length > 60 || navSeen.has(label.toLowerCase())) return;
  navSeen.add(label.toLowerCase());
  navLinks.push({ label, href: href || $(el).attr('href') || '#' });
});

// ---------------------------------------------------------------------------
// Section extraction
// ---------------------------------------------------------------------------

function extractSection($el, index) {
  const tag = $el.get(0).tagName.toLowerCase();
  const id = $el.attr('id') || null;

  // Headings
  const headings = [];
  $el.find('h1, h2, h3, h4, h5, h6').each((_, h) => {
    const t = cleanText($(h).text());
    if (t) headings.push(t);
  });

  // Text (paragraphs)
  const paragraphs = [];
  $el.find('p').each((_, p) => {
    const t = cleanText($(p).text());
    if (t) paragraphs.push(t);
  });
  let text = paragraphs.join(' ');
  if (text.length > 2000) text = text.slice(0, 2000);

  // Images (skip data: URIs)
  const images = [];
  $el.find('img').each((_, img) => {
    const src = $(img).attr('src') || '';
    if (src.startsWith('data:')) return;
    const resolved = resolveUrl(src, baseUrl);
    if (resolved) images.push({ src: resolved, alt: $(img).attr('alt') || '' });
  });

  // Links
  const links = [];
  $el.find('a').each((_, a) => {
    const linkText = cleanText($(a).text());
    const href = resolveUrl($(a).attr('href'), baseUrl);
    if (linkText && href) links.push({ text: linkText, href });
  });

  // CTA detection: any link or button matching CTA_RE
  let hasCTA = false;
  $el.find('a, button').each((_, el) => {
    if (hasCTA) return;
    const t = cleanText($(el).text());
    if (CTA_RE.test(t)) hasCTA = true;
  });

  return { index, tag, id, headings, text, images, links, hasCTA };
}

// Walk semantic top-level elements
const SEMANTIC_SELECTORS = 'body > header, body > section, body > main, body > footer, body > article';
let sectionEls = $(SEMANTIC_SELECTORS).toArray();

// Fallback: direct body children divs with > 50 chars text
if (sectionEls.length < 2) {
  sectionEls = $('body > div').toArray().filter((el) => {
    const t = cleanText($(el).text());
    return t.length > 50;
  });
}

// Final fallback: everything inside body as one section
if (sectionEls.length === 0) {
  sectionEls = $('body').toArray();
}

const sections = sectionEls.map((el, i) => extractSection($(el), i));

// ---------------------------------------------------------------------------
// Assets
// ---------------------------------------------------------------------------

const allImages = [];
const allVideos = [];

sections.forEach((sec) => {
  sec.images.forEach((img) => allImages.push({ ...img, section: sec.index }));
});

// Also catch videos not inside sections
$('video source, video[src]').each((_, el) => {
  const src = resolveUrl($(el).attr('src'), baseUrl);
  if (src) allVideos.push({ src, section: null });
});

// ---------------------------------------------------------------------------
// Stats
// ---------------------------------------------------------------------------

const bodyText = cleanText($('body').text());
const wordCount = bodyText.split(/\s+/).filter(Boolean).length;

const stats = {
  sectionCount: sections.length,
  imageCount: allImages.length,
  wordCount,
};

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

const output = {
  meta,
  nav: navLinks,
  sections,
  assets: {
    images: allImages,
    videos: allVideos,
  },
  stats,
};

process.stdout.write(JSON.stringify(output, null, 2) + '\n');
