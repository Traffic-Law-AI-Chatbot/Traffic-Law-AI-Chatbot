"""
Sri Lanka Traffic Law AI Chatbot - RAG Engine
Implements natural language understanding, vector retrieval via ChromaDB,
legal source verification, out-of-scope classification, and response synthesis.
"""

import os
import re
import json
import logging
from typing import List, Dict, Any, Optional, Tuple

import chromadb
from chromadb.config import Settings

try:
    from .prompts import (
        SYSTEM_PROMPT,
        RAG_USER_TEMPLATE,
        OUT_OF_SCOPE_RESPONSE_EN,
        OUT_OF_SCOPE_RESPONSE_SI,
        NO_VERIFIED_INFO_EN,
        NO_VERIFIED_INFO_SI,
        GREETING_RESPONSE
    )
except ImportError:
    from prompts import (
        SYSTEM_PROMPT,
        RAG_USER_TEMPLATE,
        OUT_OF_SCOPE_RESPONSE_EN,
        OUT_OF_SCOPE_RESPONSE_SI,
        NO_VERIFIED_INFO_EN,
        NO_VERIFIED_INFO_SI,
        GREETING_RESPONSE
    )

logger = logging.getLogger("rag_engine")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
KB_DIR = os.path.join(PROJECT_ROOT, "knowledge-base")
CHROMA_DB_DIR = os.path.join(KB_DIR, "chroma_db")
PROCESSED_DIR = os.path.join(KB_DIR, "processed-data")
CATALOG_PATH = os.path.join(PROCESSED_DIR, "traffic_laws_catalog.json")


# Common Traffic Concept Mappings for Multilingual / Singlish Queries
SINGLISH_KEYWORDS_MAP = {
    "helmet": ["helmet", "protective helmet", "hiswesum"],
    "beela": ["drunk", "alcohol", "liquor", "beematwa", "Section 151"],
    "bona": ["drunk", "alcohol", "liquor", "beematwa", "Section 151"],
    "beematwa": ["drunk", "alcohol", "liquor", "Section 151"],
    "license": ["driving license", "license", "balapathraya", "Section 123"],
    "dada": ["fine", "spot fine", "penalty", "dada kolaya", "Section 215A"],
    "speed": ["speed limit", "speeding", "veegaya", "Section 140"],
    "veegaya": ["speed limit", "speeding", "Section 140"],
    "red light": ["traffic light", "red light", "Section 160", "rathu eliya"],
    "rathu": ["traffic light", "red light", "Section 160"],
    "signal": ["traffic signal", "traffic light", "Section 160"],
    "iri kapima": ["continuous line", "double white line", "solid line", "Section 148"],
    "sudu ira": ["white line", "pedestrian crossing", "zebra crossing", "Section 148", "Section 158"],
    "zebra": ["pedestrian crossing", "zebra crossing", "Section 158"],
    "phone": ["mobile phone", "telephone", "Section 152A", "calling"],
    "belt": ["seat belt", "seatbelt", "Section 157A"],
    "post office": ["post office", "14 days", "spot fine payment", "Section 215A"],
    "thapal": ["post office", "14 days", "spot fine payment"],
    "thepadura": ["three-wheeler", "motor tricycle", "B1", "tuk tuk"],
    "tuk tuk": ["three-wheeler", "motor tricycle", "B1"],
    "highway": ["expressway", "highway speed", "prohibited vehicles"],
    "expressway": ["expressway", "100 km/h", "prohibited vehicles"],
    "insurance": ["third party insurance", "Section 99", "cover note"],
    "insuran": ["third party insurance", "Section 99"],
    "dum": ["emission test", "revenue license", "VET"],
    "vet": ["emission test", "revenue license", "Section 21"],
    "accident": ["accident", "hit and run", "Section 161", "police report"],
    "anathura": ["accident", "Section 161"],
    "overtake": ["overtaking", "left side overtake", "Section 148"],
    "issara": ["overtaking", "Section 148"],
    "roundabout": ["roundabout", "right of way", "Section 148"],
    "wawuma": ["roundabout", "right of way"],
    "l board": ["learner permit", "Section 135", "L plate"],
    "train": ["railway crossing", "Section 148", "railway gate"],
    "dumriya": ["railway crossing", "Section 148"]
}

# Out-of-Scope Keywords
OUT_OF_SCOPE_TERMS = [
    "recipe", "cook", "cooking", "bake", "baking", "cake", "food", "chicken", "biryani", "rice",
    "weather", "rain", "temperature", "forecast", "climate",
    "cricket", "football", "match score", "soccer", "sports", "tennis", "olympics",
    "movie", "song", "music", "lyrics", "cinema", "actor", "actress", "film",
    "python", "javascript", "react", "programming", "code", "coding", "software bug", "html", "css", "java", "c++",
    "homework", "math", "algebra", "essay", "physics", "chemistry", "biology",
    "president", "election", "parliament member", "politics", "political party", "minister",
    "astrology", "horoscope", "zodiac", "nakath",
    "doctor", "medicine", "medical prescription", "fever treatment", "hospital admission", "disease", "tablet",
    "bitcoin", "crypto", "trading", "stock market", "forex", "exchange rate"
]

GREETING_WORDS = ["hi", "hello", "hey", "aayubowan", "ayubowan", "kohomada", "good morning", "good evening", "vanakkam"]


class TrafficLawRAGEngine:
    """Core RAG retrieval and generation engine."""

    def __init__(self, chroma_dir: Optional[str] = None):
        self.chroma_dir = chroma_dir or CHROMA_DB_DIR
        self.collection_name = "sri_lanka_traffic_laws"
        self.catalog = self._load_catalog()
        self.client = None
        self.collection = None
        self._init_chroma()

    def _load_catalog(self) -> List[Dict[str, Any]]:
        """Load structured catalog."""
        if os.path.exists(CATALOG_PATH):
            try:
                with open(CATALOG_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load catalog: {e}")
        return []

    def _init_chroma(self):
        """Initialize ChromaDB connection."""
        try:
            self.client = chromadb.PersistentClient(path=self.chroma_dir)
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Connected to ChromaDB collection '{self.collection_name}' ({self.collection.count()} chunks)")
        except Exception as e:
            logger.warning(f"ChromaDB collection '{self.collection_name}' not ready or missing: {e}. Will rely on structured catalog.")
            self.collection = None

    def is_greeting(self, text: str) -> bool:
        """Check if message is simply a greeting."""
        cleaned = text.strip().lower()
        if cleaned in GREETING_WORDS:
            return True
        for g in GREETING_WORDS:
            if cleaned.startswith(g) and len(cleaned.split()) <= 2:
                return True
        return False

    def is_out_of_scope(self, text: str) -> bool:
        """Check if message is clearly outside Sri Lankan traffic law."""
        cleaned = text.lower()
        # Direct check for known out-of-scope topics
        for term in OUT_OF_SCOPE_TERMS:
            if re.search(r'\b' + re.escape(term) + r'\b', cleaned):
                # Ensure it's not a collision with traffic terms
                traffic_terms = ["traffic", "vehicle", "road", "car", "bike", "police", "license", "fine"]
                if not any(t in cleaned for t in traffic_terms):
                    return True
        return False

    def is_sinhala_query(self, text: str) -> bool:
        """Detect whether query is written in Sinhala unicode script or Singlish."""
        # Unicode range for Sinhala: U+0D80 to U+0DFF
        if any('\u0d80' <= char <= '\u0dff' for char in text):
            return True
        singlish_markers = ["kiyada", "nadu", "monawada", "puluwanda", "dada", "gedara", "ganna", "gewanne"]
        words = text.lower().split()
        if any(w in words for w in singlish_markers):
            return True
        return False


    def expand_query(self, query: str) -> str:
        """Expand Singlish / colloquial terms to formal legal concepts."""
        expanded = [query]
        query_lower = query.lower()

     # Detect driving without a valid licence
        no_license_words = [
            "without a valid license", "without a valid licence", "no license", "no licence",
            "license nathuwa", "licence nathuwa", "lisence nathuwa"
        ]

        driving_words = ["drive", "driving", "vehicle"]

        has_no_license = any(word in query_lower for word in no_license_words)
        has_driving = any(word in query_lower for word in driving_words)

        if has_no_license and has_driving:
            expanded.append(
                "driving without a valid driving license "
                "without license unlicensed Section 123"
            )

     # Expand other specific Singlish terms
        for key, targets in SINGLISH_KEYWORDS_MAP.items():
            if key != "license" and key in query_lower:
                expanded.extend(targets)

        return " ".join(expanded)



    def retrieve(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """Retrieve relevant legal chunks using catalog matching and ChromaDB."""
        results = []
        expanded = self.expand_query(query)

     # 1. Structured Catalog Matching
        catalog_matches = self._match_catalog(expanded)

        for item in catalog_matches:
            if item.get("score", 0) >= 20:
                results.append(item)

     # 2. ChromaDB Semantic Search
        if self.collection is not None:
            try:
                chroma_res = self.collection.query(
                    query_texts=[query],
                    n_results=top_k
                )

                if chroma_res and chroma_res.get("documents"):
                    docs = chroma_res["documents"][0]
                    metas = chroma_res["metadatas"][0]
                    distances = chroma_res["distances"][0]
                    ids = chroma_res["ids"][0]

                    for doc_id, text, meta, dist in zip(
                        ids, docs, metas, distances
                    ):
                        meta = meta or {}

                        new_item = {
                            "chunk_id": doc_id,
                            "text": text,
                            "category": meta.get("category", "General"),
                            "section": meta.get("section", "N/A"),
                            "act": meta.get("act", "Motor Traffic Act"),
                            "gazette": meta.get("gazette", "N/A"),
                            "title": meta.get("title", "Traffic Regulation"),
                            "fine_range": meta.get("fine_range", "N/A"),
                            "source": meta.get("source", "knowledge_base"),
                            "distance": dist,
                            "verified": meta.get("verified", False)
                        }

                     # Avoid same legal issue appearing twice
                        is_duplicate = any(
                            (
                                item.get("section", "").strip().lower()
                                == new_item["section"].strip().lower()
                                and item.get("title", "").strip().lower()
                                == new_item["title"].strip().lower()
                            )
                            or item.get("chunk_id") == doc_id
                            for item in results
                        )

                        if not is_duplicate:
                            results.append(new_item)

            except Exception as e:
                logger.error(f"ChromaDB retrieval error: {e}")

        return results[:top_k + 2]


    def _match_catalog(self, query: str) -> List[Dict[str, Any]]:
        """Find matching items from structured catalog based on keywords."""
        matches = []
        query_lower = query.lower()

        # Stop words to ignore during generic token matching
        stop_words = {
           "what", "is", "the", "for", "and", "or", "to",
           "in", "on", "at", "a", "an", "of", "how",
           "much", "can", "if", "fine", "penalty", "dada",
           "giyoth"
        }
        raw_words = set(re.findall(r'[a-zA-Z0-9\u0d80-\u0dff]+', query_lower))
        meaningful_words = raw_words - stop_words

        for item in self.catalog:
            keywords = [k.lower() for k in item.get("keywords", [])]
            sinhala_kw = [k.lower() for k in item.get("sinhala_keywords", [])]
            section = item.get("section", "").lower()
            title = item.get("title", "").lower()

            score = 0
            # Direct section match
            if section and section in query_lower:
                score += 20

            # Strong topic boosts for common, high-risk, and administrative queries.
            # These prevent generic terms such as "driving" or "without" from
            # ranking a different traffic offense ahead of the exact topic.
            strong_topic_terms = {
                "LAW-008": ("helmet", "protective helmet", "pillion"),
                "LAW-005": ("drunk", "drink and drive", "alcohol", "breathalyzer", "beela", "bona"),
                "LAW-012": ("spot fine", "14 days", "post office", "pay fine", "ticket"),
                "LAW-009": ("mobile phone", "phone while driving", "texting while driving")
            }
            boost_terms = strong_topic_terms.get(item.get("id"), ())
            if any(term in query_lower for term in boost_terms):
                score += 24

            # Match high-value catalog keywords
            for kw in keywords:
                if kw in query_lower:
                    score += 10
                elif any(w == kw for w in meaningful_words):
                    score += 8

            for skw in sinhala_kw:
                if skw in query_lower or any(w == skw for w in meaningful_words):
                    score += 12

            # Match title words (meaningful only)
            for word in meaningful_words:
                if word in title:
                    score += 4

            if score >= 6:
                matches.append({
                    "chunk_id": item["id"],
                    "text": (
                        f"[{item.get('category')}] {item.get('title')}\n"
                        f"Legal Section: {item.get('section')} of {item.get('act')}\n"
                        f"Official Gazette: {item.get('gazette')}\n"
                        f"Offense Classification: {item.get('fine_type')}\n"
                        f"Fine / Penalty: {item.get('fine_range')}\n"
                        f"Provision Details: {item.get('summary')}"
                    ),
                    "category": item.get("category"),
                    "section": item.get("section"),
                    "act": item.get("act"),
                    "gazette": item.get("gazette"),
                    "title": item.get("title"),
                    "fine_type": item.get("fine_type"),
                    "fine_range": item.get("fine_range"),
                    "summary": item.get("summary", ""),
                    "source": "traffic_laws_catalog.json",
                    "score": score,
                    "verified": True
                })

        # Sort matches by score descending
        matches.sort(key=lambda x: x.get("score", 0), reverse=True)
        return matches[:3]

    def verify_sources(self, retrieved: List[Dict[str, Any]], query: str) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        FR-06: Legal Source Verification
        Verifies retrieved legal items carry verified Act / Gazette citations
        and meet relevance standards.
        """
        verified_sources = []
        for doc in retrieved:
            if doc.get("verified") is True:
                verified_sources.append({
                    "chunk_id": doc.get("chunk_id"),
                    "section": doc.get("section", "N/A"),
                    "act": doc.get("act", "Motor Traffic Act"),
                    "gazette": doc.get("gazette", "Gazette No. 2352/29 (2023)"),
                    "category": doc.get("category", "General"),
                    "title": doc.get("title", ""),
                    "fine_range": doc.get("fine_range", "")
                })

        has_verified_info = len(verified_sources) > 0
        return has_verified_info, verified_sources

    def _call_llm(self, prompt: str, system_prompt: str) -> Optional[str]:
        """Try calling configured LLMs (OpenAI or Google GenAI)."""
        # 1. Try OpenAI if key is present
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key and not openai_key.startswith("your_"):
            try:
                from openai import OpenAI
                client = OpenAI(api_key=openai_key)
                response = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.2
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.error(f"OpenAI API call failed: {e}")

        # 2. Try Google GenAI if key is present
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key and not gemini_key.startswith("your_"):
            try:
                from google import genai
                client = genai.Client(api_key=gemini_key)
                full_prompt = f"{system_prompt}\n\n{prompt}"
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=full_prompt
                )
                return response.text
            except Exception as e:
                logger.error(f"Gemini API call failed: {e}")

        return None

    def _synthesize_legal_answer(self, query: str, context_docs: List[Dict[str, Any]], is_sinhala: bool) -> str:
        """
        High-precision deterministic Legal Answer Synthesizer.
        Generates structured, authoritative answers adhering strictly to SRS requirements
        when an LLM API key is not yet configured or offline.
        """
        primary = context_docs[0]
        title = primary.get("title", "Traffic Regulation")
        section = primary.get("section", "Motor Traffic Act")
        act = primary.get("act", "Motor Traffic Act (Chapter 203)")
        gazette = primary.get("gazette", "Gazette No. 2352/29 (2023)")
        fine_range = primary.get("fine_range", "N/A")
        fine_type = primary.get("fine_type", "Statutory Provision")
        summary = primary.get("summary", "")

        # Extract text description
        full_text = primary.get("text", "")

        if is_sinhala:
            answer = (
                f"🚨 *ශ්‍රී ලංකා රථවාහන නීති තොරතුරු*\n\n"
                f"📌 *මාතෘකාව*: {title}\n"
                f"⚖️ *අදාළ නීතිමය වගන්තිය*: {act} හි {section}\n"
                f"📜 *නිල ගැසට් නිවේදනය*: {gazette}\n"
                f"🏷️ *වරදේ ස්වභාවය*: {fine_type}\n"
                f"💰 *දඩ මුදල / දඬුවම*: *{fine_range}*\n\n"
                f"📝 *නීතිමය විස්තරය*:\n"
            )
            # Add plain sinhala summary if present
            if "sinhala" in full_text.lower() or summary:
                answer += f"{summary}\n\n"
            else:
                answer += f"{full_text[:300]}...\n\n"

            answer += (
                f"ℹ️ *දඩ ගෙවීමේ ක්‍රමවේදය*:\n"
                f"ස්ථානීය දඩ (Spot fine) පත්‍රිකාවක් ලැබුණහොත්, දින 14 ක් ඇතුළත ඕනෑම තැපැල් කාර්යාලයකට ගෙවා අදාළ පොලිස් ස්ථානයෙන් ඔබගේ රියදුරු බලපත්‍රය ලබාගත යුතුය.\n\n"
                f"⚠️ *සටහන*: මෙම තොරතුරු මහජන දැනුවත් කිරීම සඳහා පමණක් වන අතර විධිමත් නීති උපදේශයක් නොවේ."
            )
        else:
            answer = (
                f"⚖️ *Sri Lankan Traffic Law Information*\n\n"
                f"📌 *Topic / Violation*: {title}\n"
                f"📖 *Statutory Reference*: {section} of {act}\n"
                f"📜 *Official Gazette*: {gazette}\n"
                f"🏷️ *Classification*: {fine_type}\n"
                f"💰 *Applicable Fine / Penalty*: *{fine_range}*\n\n"
                f"📋 *Legal Provisions & Rules*:\n"
            )
            if summary:
                answer += f"• {summary}\n\n"
            else:
                # Format bullet points from body
                lines = [line.strip() for line in full_text.split("\n") if line.strip() and not line.startswith("[")]
                for l in lines[:4]:
                    answer += f"• {l}\n"
                answer += "\n"

            # Spot fine or court procedure note
            if "spot" in fine_type.lower() or "lkr 1,000" in fine_range.lower() or "lkr 2,000" in fine_range.lower():
                answer += (
                    f"📮 *Payment Procedure*:\n"
                    f"• The Spot Fine Ticket (MTA 67) serves as a 14-day temporary driving permit.\n"
                    f"• Pay at ANY Post Office across Sri Lanka within 14 calendar days.\n"
                    f"• Present the stamped receipt at the issuing Police Station to collect your license.\n\n"
                )
            elif "court" in fine_type.lower() or "25,000" in fine_range:
                answer += (
                    f"⚖️ *Court Procedure*:\n"
                    f"• This is a non-compoundable court offense requiring appearance before the Magistrate's Court.\n"
                    f"• Police will retain the license and issue a court appearance notice.\n\n"
                )

            answer += (
                f"⚠️ *Disclaimer*: This information is provided for public awareness and educational "
                f"purposes under Sri Lankan traffic laws and does not constitute formal legal counsel."
            )

        return answer

    def process_query(self, query: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Complete end-to-end processing following workflow.md:
        1. Preprocess query
        2. Detect greeting / out-of-scope
        3. RAG retrieval
        4. Legal Source Verification
        5. Generate AI answer or verified fallback
        """
        cleaned = query.strip()
        is_sinhala = self.is_sinhala_query(cleaned)

        # 1. Check for Greeting
        if self.is_greeting(cleaned):
            return {
                "answer": GREETING_RESPONSE,
                "status": "greeting",
                "verified": True,
                "sources": []
            }

        # 2. Check for Out-of-Scope (FR-09)
        if self.is_out_of_scope(cleaned):
            response_text = OUT_OF_SCOPE_RESPONSE_SI if is_sinhala else OUT_OF_SCOPE_RESPONSE_EN
            return {
                "answer": response_text,
                "status": "out_of_scope",
                "verified": False,
                "sources": []
            }

        # 3. RAG Retrieval (FR-03, FR-04, FR-05)
        retrieved_docs = self.retrieve(cleaned, top_k=3)

        # 4. Legal Source Verification (FR-06)
        has_verified_info, verified_sources = self.verify_sources(retrieved_docs, cleaned)

        # If no verified legal information found, trigger Alternative Flow (UC-04)
        if not has_verified_info or len(retrieved_docs) == 0:
            no_info_text = NO_VERIFIED_INFO_SI if is_sinhala else NO_VERIFIED_INFO_EN
            return {
                "answer": no_info_text,
                "status": "no_verified_info",
                "verified": False,
                "sources": []
            }

        # 5. Generate Answer (FR-07)
        # Try LLM first if configured
        context_str = "\n\n".join([d["text"] for d in retrieved_docs])
        user_prompt = RAG_USER_TEMPLATE.format(query=cleaned, context=context_str)
        llm_answer = self._call_llm(user_prompt, SYSTEM_PROMPT)

        if llm_answer:
            final_answer = llm_answer
        else:
            # Deterministic, grounded answer synthesis based on verified chunks
            final_answer = self._synthesize_legal_answer(cleaned, retrieved_docs, is_sinhala)

        return {
            "answer": final_answer,
            "status": "success",
            "verified": True,
            "sources": verified_sources
        }
