from ..extensions import neo4j_driver

class Neo4jService:
    @staticmethod
    def execute_query(query, parameters=None, db=None):
        with neo4j_driver.get_session() as session:
            result = session.run(query, parameters)
            return [record.data() for record in result]

    @staticmethod
    def clear_graph():
        """
        Delete ALL nodes and relationships in the graph.
        WARNING: This is a destructive operation.
        """
        query = """
        MATCH (n)
        DETACH DELETE n
        """
        try:
            with neo4j_driver.get_session() as session:
                session.run(query)
            return True
        except Exception as e:
            print(f"Error clearing graph: {e}")
            return False

    @staticmethod
    def delete_document_kg(filename):
        """
        Delete all nodes and relationships associated with a document.
        """
        query = """
        MATCH (d:Document {filename: $filename})
        DETACH DELETE d
        """
        # Note: If we have concepts that are ONLY connected to this document, we might want to delete them too.
        # But concepts might be shared. For now, we just delete the Document node and its edges.
        # To delete orphaned concepts:
        query_orphans = """
        MATCH (c:Concept)
        WHERE NOT (c)--()
        DELETE c
        """
        
        try:
            with neo4j_driver.get_session() as session:
                session.run(query, {'filename': filename})
                session.run(query_orphans)
            return True
        except Exception as e:
            print(f"Error deleting KG for {filename}: {e}")
            return False

    @staticmethod
    def get_stats():
        """
        Retrieve statistics about the number of nodes and relationships in the graph.
        """
        query = """
        MATCH (n)
        RETURN count(n) as node_count
        """
        nodes = Neo4jService.execute_query(query)
        
        query_rels = """
        MATCH ()-[r]->()
        RETURN count(r) as rel_count
        """
        rels = Neo4jService.execute_query(query_rels)
        
        return {
            "nodes": nodes[0]['node_count'] if nodes else 0,
            "relationships": rels[0]['rel_count'] if rels else 0
        }

    @staticmethod
    def build_kg_from_text(text, filename):
        """
        Build KG from text using LLM extraction.
        """
        # Avoid circular import
        from .llm_service import LLMService
        
        # 1. Create Document Node
        query_doc = """
        MERGE (d:Document {filename: $filename})
        RETURN d
        """
        Neo4jService.execute_query(query_doc, {'filename': filename})
        
        # 2. Extract Triples via LLM
        data = LLMService.extract_triples(text)
        
        if not data:
            print(f"No data extracted for {filename}")
            return False
            
        # 3. Create Entities
        for entity in data.get('entities', []):
            try:
                # Sanitize label (Neo4j labels can't be parameterized easily in MERGE)
                # Using a generic 'Concept' label for all, and adding specific type as property or secondary label
                # For simplicity, we use 'Concept' and store 'type' property.
                query_node = """
                MERGE (e:Concept {name: $name})
                SET e.type = $type
                """
                Neo4jService.execute_query(query_node, {'name': entity['name'], 'type': entity.get('type', 'Concept')})
                
                # Link Document to Entity (CONTAINS)
                query_link_doc = """
                MATCH (d:Document {filename: $filename})
                MATCH (e:Concept {name: $name})
                MERGE (d)-[:MENTIONS]->(e)
                """
                Neo4jService.execute_query(query_link_doc, {'filename': filename, 'name': entity['name']})
            except Exception as e:
                print(f"Error creating node {entity}: {e}")
                
        # 4. Create Relationships
        for rel in data.get('relationships', []):
            try:
                # Sanitize relationship type (must be valid identifier)
                rel_type = rel['type'].upper().replace(' ', '_')
                if not rel_type:
                    rel_type = "RELATED_TO"
                    
                # Using string formatting for relationship type (safe if we trust LLM/sanitize, otherwise potentially risky but standard param not supported for rel type)
                # We'll use a whitelist or strict regex in prod. Here we assume basic safety.
                import re
                rel_type = re.sub(r'[^A-Z0-9_]', '_', rel_type)
                
                query_rel = f"""
                MATCH (s:Concept {{name: $source}})
                MATCH (t:Concept {{name: $target}})
                MERGE (s)-[:{rel_type}]->(t)
                """
                Neo4jService.execute_query(query_rel, {'source': rel['source'], 'target': rel['target']})
            except Exception as e:
                print(f"Error creating rel {rel}: {e}")
                
        return True

    @staticmethod
    def get_graph_data(limit=1000):
        # 1. Fetch Relationships
        query_rels = """
        MATCH (n)-[r]->(m)
        RETURN n, r, m
        LIMIT $limit
        """
        
        # 2. Fetch Isolated Nodes (optional, if you want to show nodes without edges)
        query_nodes = """
        MATCH (n)
        WHERE NOT (n)--()
        RETURN n
        LIMIT $limit
        """
        
        with neo4j_driver.get_session() as session:
            # Run relationships query
            result_rels = session.run(query_rels, {'limit': limit})
            
            nodes = []
            links = []
            node_ids = set()
            
            # Helper to format node from raw Neo4j object
            def format_node(node):
                # Handle ID (Neo4j 5.x uses element_id, 4.x uses id)
                node_id = getattr(node, 'element_id', None) 
                if node_id is None:
                    node_id = str(node.id)
                
                # Handle Labels
                labels = list(node.labels)
                label = labels[0] if labels else 'Unknown'
                
                # Handle Properties
                props = dict(node.items())
                
                return {
                    'id': node_id,
                    'label': label,
                    'properties': props
                }

            # Process relationships
            for record in result_rels:
                n = record['n']
                m = record['m']
                r = record['r']
                
                n_obj = format_node(n)
                m_obj = format_node(m)
                
                if n_obj['id'] not in node_ids:
                    nodes.append(n_obj)
                    node_ids.add(n_obj['id'])
                    
                if m_obj['id'] not in node_ids:
                    nodes.append(m_obj)
                    node_ids.add(m_obj['id'])
                
                # Handle Relationship ID
                r_id = getattr(r, 'element_id', None)
                if r_id is None:
                    r_id = str(r.id)

                links.append({
                    'id': r_id,
                    'source': n_obj['id'],
                    'target': m_obj['id'],
                    'type': r.type,
                    'properties': dict(r.items())
                })
            
            # If we still have room under the limit, fetch isolated nodes
            remaining_limit = limit - len(nodes)
            if remaining_limit > 0:
                result_nodes = session.run(query_nodes, {'limit': remaining_limit})
                for record in result_nodes:
                    n = record['n']
                    n_obj = format_node(n)
                    if n_obj['id'] not in node_ids:
                        nodes.append(n_obj)
                        node_ids.add(n_obj['id'])

            return {'nodes': nodes, 'links': links}
