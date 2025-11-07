import heapq
import math

# Helper function for pretty printing
def print_routing_table(router_id, spt):
    """Prints the IS-IS routing table results neatly."""
    print(f"\n--- IS-IS Routing Table for Intermediate System (IS) {router_id} ---")
    print("Destination | Metric | Path (Metric Cost)")
    print("------------|--------|------------------")
    for dest, (cost, path) in sorted(spt.items()):
        # Exclude the router itself
        if dest == router_id:
            continue
            
        # Determine the next hop for the routing table
        next_hop = path[1] if len(path) > 1 else dest

        print(f"    {dest}       | {cost:6} | {next_hop} (Path: {' -> '.join(path)})")
    print("-----------------------------------")


class IS_IS_Router:
    """Represents an Intermediate System (IS) in the network for IS-IS simulation."""
    def __init__(self, router_id, links):
        self.id = router_id
        # { Neighbor_ID: link_metric } -> This is the router's own Link State PDU data
        self.links = links
        # { Router_ID: { Neighbor_ID: link_metric, ... }, ... }
        # This is the synchronized Link State Database (LSPDB)
        self.lspdb = {router_id: self.links} 
        self.routing_table = {}

    def generate_lsp(self):
        """Generates the Link State PDU (LSP) for this router."""
        # An LSP is similar to an LSA in OSPF
        return self.id, self.links

    def flood_lsp(self, new_lsp_router_id, new_lsp_links):
        """
        Updates the LSPDB with a received LSP.
        Returns True if the LSPDB was modified.
        """
        modified = False
        
        # Simple check for new or updated link state
        if self.lspdb.get(new_lsp_router_id) != new_lsp_links:
            self.lspdb[new_lsp_router_id] = new_lsp_links
            modified = True
            
        return modified

    def run_dijkstra(self):
        """
        Computes the Shortest Path Tree (SPT) from this router using Dijkstra's algorithm 
        based on the synchronized LSPDB.
        """
        # Distances: { Destination_ID: cost }
        distances = {node: math.inf for node in self.lspdb.keys()}
        distances[self.id] = 0
        
        # Paths: { Destination_ID: [path_node_1, path_node_2, ...] }
        paths = {self.id: [self.id]} 

        # Priority Queue: (cost, router_id)
        priority_queue = [(0, self.id)]

        while priority_queue:
            current_cost, current_node = heapq.heappop(priority_queue)

            if current_cost > distances[current_node]:
                continue

            # Get the link state data for the current node from the LSPDB
            if current_node in self.lspdb:
                # Iterate over the neighbors/links advertised by current_node
                for neighbor, link_cost in self.lspdb[current_node].items():
                    new_cost = current_cost + link_cost

                    if new_cost < distances.get(neighbor, math.inf):
                        distances[neighbor] = new_cost
                        
                        # Update path: take the path to current_node and append the neighbor
                        paths[neighbor] = paths[current_node] + [neighbor]
                        
                        heapq.heappush(priority_queue, (new_cost, neighbor))

        # Build the final SPT result { Dest: (Cost, Path) }
        spt = {}
        for dest in self.lspdb.keys():
            if dest in distances:
                spt[dest] = (distances[dest], paths.get(dest, []))
            
        return spt

def simulate_isis(routers):
    """
    Simulates the IS-IS convergence process: LSP flooding and SPT calculation.
    """
    print("--- Starting IS-IS Simulation (Link State) ---")
    
    # 1. Initialization/Initial LSP Flooding
    initial_lsps = {router_id: router.generate_lsp() for router_id, router in routers.items()}
    
    # Simulate flooding in a few rounds to ensure LSPDB synchronization
    convergence_iterations = 5 
    
    updates_sent = []
    # Send all initial LSPs to neighbors
    for sender_id, router in routers.items():
        lsa_id, lsa_links = router.generate_lsp()
        for neighbor_id in router.links.keys():
            updates_sent.append((sender_id, neighbor_id, lsa_id, lsa_links))

    
    for iteration in range(1, convergence_iterations + 1):
        network_modified = False
        updates_for_next_round = []

        # Process all received updates from the previous round
        for _, receiver_id, lsp_id, lsp_links in updates_sent:
            receiver = routers[receiver_id]
            
            # Update LSPDB
            if receiver.flood_lsp(lsp_id, lsp_links):
                network_modified = True
                
                # Flood the new LSP to its own neighbors
                for neighbor_id in receiver.links.keys():
                    updates_for_next_round.append((receiver_id, neighbor_id, lsp_id, lsp_links))

        updates_sent = updates_for_next_round
        
        if not network_modified:
            print(f"\n*** Network Converged after {iteration} flooding iterations. LSPDBs are synchronized. ***")
            break
            
    # 2. Final SPT Calculation
    print("\n--- Calculating Shortest Path Tree (SPT) for each Intermediate System (IS) ---")
    final_spts = {}
    for router_id, router in sorted(routers.items()):
        spt = router.run_dijkstra()
        final_spts[router_id] = spt
        print_routing_table(router_id, spt)


    print("\n--- IS-IS Comparison Observation ---")
    print("IS-IS is functionally very similar to OSPF, both using Link State and Dijkstra's algorithm.")
    print("Key difference is primarily in packet formats, addressing, and the separation of routing levels (Level 1/2) for hierarchy, which is not fully simulated here.")
    print("IS-IS is historically popular in large service provider networks due to its architecture and flexibility.")


# --- Define Network Topology (Task 4, Step 1) ---
# Links: {Router_ID: {Neighbor_ID: metric_cost}}
NETWORK_TOPOLOGY = {
    'R1': {'R2': 3, 'R4': 1, 'R3': 2},
    'R2': {'R1': 3, 'R3': 1},
    'R3': {'R1': 2, 'R2': 1, 'R4': 3, 'R5': 5},
    'R4': {'R1': 1, 'R3': 3},
    'R5': {'R3': 5}
}

if __name__ == "__main__":
    # Create router objects
    routers = {}
    for router_id, links in NETWORK_TOPOLOGY.items():
        routers[router_id] = IS_IS_Router(router_id, links)

    # Run the simulation
    simulate_isis(routers)
