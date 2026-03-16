import dashscope
from dashscope import Generation
from .neo4j_service import Neo4jService
from flask import current_app

class LLMService:
    @staticmethod
    def summarize_text(text):
        """
        Generate a summary of the provided text using LLM.
        """
        api_key = current_app.config.get('DASHSCOPE_API_KEY')
        if not api_key:
            return "Error: API Key not configured."
            
        dashscope.api_key = api_key
        
        # Truncate text to avoid token limits (approx 10k chars for summary)
        truncated_text = text[:10000]
        
        prompt = f"""
        请阅读以下文本，并提供一个简洁的摘要（Summary）。
        摘要应概括文本的主要内容、关键概念和核心观点。
        
        文本内容:
        {truncated_text}
        """
        
        try:
            response = Generation.call(
                model='qwen-turbo',
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
            )
            
            if response.status_code == 200:
                return response.output.choices[0]['message']['content']
            else:
                return f"Error from LLM: {response.code} - {response.message}"
        except Exception as e:
            return f"Exception calling LLM: {str(e)}"

    @staticmethod
    def extract_triples(text):
        """
        Extract entities and relationships from text using LLM.
        Returns a JSON object with 'entities' and 'relationships'.
        """
        api_key = current_app.config.get('DASHSCOPE_API_KEY')
        if not api_key:
            print("Error: API Key not configured.")
            return None
            
        dashscope.api_key = api_key
        
        # Limit text length to avoid token limits (simple truncation)
        # In production, use a sliding window.
        truncated_text = text[:6000] 
        
        prompt = f"""
        你是一个知识图谱专家。请从下面的文本中提取实体（Entities）和关系（Relationships）。
        
        要求：
        1. 提取计算机科学领域的专业术语作为实体。
        2. 提取实体之间的语义关系。
        3. 输出必须是严格的JSON格式，不要包含Markdown代码块标记（如 ```json）。
        4. JSON结构如下：
        {{
            "entities": [
                {{"name": "实体名", "type": "实体类型(如Concept, Technology, Person等)"}}
            ],
            "relationships": [
                {{"source": "源实体名", "target": "目标实体名", "type": "关系类型(如CONTAINS, USES, IS_A等)"}}
            ]
        }}
        
        文本内容:
        {truncated_text}
        """
        
        try:
            response = Generation.call(
                model='qwen-turbo',
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
            )
            
            if response.status_code == 200:
                content = response.output.choices[0]['message']['content']
                print(f"DEBUG: LLM Response Content: {content[:500]}...") # Log first 500 chars
                
                # Clean up potential markdown formatting
                content = content.replace('```json', '').replace('```', '').strip()
                
                # Attempt to find JSON start/end if there's extra text
                try:
                    import json
                    return json.loads(content)
                except json.JSONDecodeError:
                     # Try to regex extract JSON
                    import re
                    match = re.search(r'\{.*\}', content, re.DOTALL)
                    if match:
                        try:
                            return json.loads(match.group(0))
                        except:
                            pass
                            
                    print(f"Failed to decode JSON from LLM: {content}")
                    return None
            else:
                print(f"Error from LLM: {response.code} - {response.message}")
                return None
                
        except Exception as e:
            print(f"Exception calling LLM: {str(e)}")
            return None

    @staticmethod
    def extract_keywords(text):
        """
        Use LLM to extract search keywords from a user question.
        """
        api_key = current_app.config.get('DASHSCOPE_API_KEY')
        if not api_key:
            return []
            
        dashscope.api_key = api_key
        prompt = f"""
        请从以下用户问题中提取用于搜索知识图谱的关键词。
        只返回关键词列表，用逗号分隔，不要包含其他内容。
        保留专有名词（如 Java, Python, JVM, Spring等）。
        不要包含“帮我”，“梳理”，“一下”等无关动词。
        
        问题: {text}
        关键词:
        """
        try:
            response = Generation.call(
                model='qwen-turbo',
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
            )
            if response.status_code == 200:
                content = response.output.choices[0]['message']['content']
                # Split by comma or newline
                keywords = [k.strip() for k in content.replace('\n', ',').split(',') if k.strip()]
                return keywords
            return []
        except:
            return []

    @staticmethod
    def get_answer(question):
        # 1. Retrieval (Agentic RAG: Extract keywords -> Search Neo4j)
        context_data = []
        context_text = ""
        
        try:
            # Step 1: LLM Keyword Extraction
            llm_keywords = LLMService.extract_keywords(question)
            
            # Step 2: Fallback to regex/basic split if LLM fails or returns empty
            import re
            # Extract English words (potential tech terms) and Chinese chunks
            basic_keywords = re.findall(r'[a-zA-Z0-9]+', question)
            
            # Combine unique keywords
            all_keywords = list(set(llm_keywords + basic_keywords))
            
            # If still empty (e.g. pure short Chinese query like "你好"), use whole question
            if not all_keywords and len(question) < 10:
                all_keywords = [question]
                
            print(f"DEBUG: Search Keywords: {all_keywords}")

            found_nodes = set()
            
            # Query Neo4j with fuzzy matching
            query = """
            MATCH (n:Concept)
            WHERE n.name =~ '(?i).*' + $keyword + '.*'
            RETURN n.name as name
            LIMIT 5
            """
            
            for kw in all_keywords:
                if not kw: continue
                nodes = Neo4jService.execute_query(query, {'keyword': kw})
                for n in nodes:
                    found_nodes.add(n['name'])
            
            # Step 3: Fetch context for found nodes
            triples = []
            # Limit to top 5 relevant nodes to avoid context overflow
            for name in list(found_nodes)[:5]: 
                query_rels = """
                MATCH (s:Concept {name: $name})-[r]-(t:Concept)
                RETURN s.name as source, type(r) as rel, t.name as target
                LIMIT 10
                """
                rels = Neo4jService.execute_query(query_rels, {'name': name})
                for r in rels:
                    triple_str = f"({r['source']}) -[{r['rel']}]-> ({r['target']})"
                    triples.append(triple_str)
                    
            if triples:
                context_data = list(set(triples)) # Remove duplicates
                context_text = "相关知识图谱信息 (推理路径):\n" + "\n".join(context_data)
            else:
                context_text = "未在知识图谱中找到直接相关信息。"
                
        except Exception as e:
            print(f"Retrieval error: {e}")
            context_text = f"检索出错: {str(e)}"

        # 2. Call Qwen-Flash
        api_key = current_app.config.get('DASHSCOPE_API_KEY')
        if not api_key:
            return {"answer": "Error: API Key not configured.", "context": []}
            
        dashscope.api_key = api_key
        
        prompt = f"""
        你是一个计算机教材知识助手。请根据用户的问题回答。
        请利用以下检索到的知识图谱信息来增强你的回答（如果相关）：
        
        {context_text}
        
        用户问题: {question}
        
        要求：
        1. 如果知识图谱提供了相关信息，请优先基于图谱回答，并显式引用图谱中的关系（例如：“根据知识图谱，A 包含 B...”）。
        2. 如果图谱信息不足，请利用你自己的知识回答，但要说明图谱中暂无相关数据。
        3. 回答要条理清晰。
        """
        
        try:
            response = Generation.call(
                model='qwen-turbo', 
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
            )
            
            if response.status_code == 200:
                answer = response.output.choices[0]['message']['content']
                return {
                    "answer": answer,
                    "context": context_data
                }
            else:
                return {
                    "answer": f"Error from LLM: {response.code} - {response.message}",
                    "context": []
                }
                
        except Exception as e:
            return {
                "answer": f"Exception calling LLM: {str(e)}",
                "context": []
            }
