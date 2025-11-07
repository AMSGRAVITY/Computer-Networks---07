import heapq
import math

# Helper function for pretty printing
def print_spt(router_id, spt):
    """Prints the Shortest Path Tree (SPT) results neatly."""
    print(f"\n--- SPT & Routing Table for Router {router_id} ---")
    print("Destination | Cost | Path")
    print("------------|------|-------------")
    for dest, (cost, path) in sorted(spt.items()):
        # Exclude the router itself
        if dest == router_id:
            continue
        
        # Determine the next hop for the routing table
        next_hop = path[1] if len(path) > 1 else dest

        print(f"    {dest}       | {cost:4} | {' -> '.join(path).ljust(15)}")
    print("-----------------------------------")


class OSPFRouter:
    """Represents a router in the network for OSPF simulation."""
    def __init__(self, router_id, links):
        self.id = router_id
        # { Neighbor_ID: link_cost } -> This is the router's own LSA data
        self.links = links
        # { Router_ID: { Neighbor_ID: link_cost, ... }, ... }
        # This is the synchronized Link State Database (LSDB)
        self.lsdb = {router_id: self.links} 
        self.routing_table = {}

    def generate_lsa(self):
        """Generates the Link State Advertisement for this router."""
        # An LSA is essentially a list of the router's direct links and their costs
        return self.id, self.links

    def flood_lsa(self, new_lsa_router_id, new_lsa_links):
        """
        Updates the LSDB with a received LSA. 
        In a real network, this would involve sequencing/aging to prevent stale data.
        Returns True if the LSDB was modified.
        """
        modified = False
        
        # Simple check for new or updated link state
        # In a full simulation, we'd check sequence numbers
        if self.lsdb.get(new_lsa_router_id) != new_lsa_links:
            self.lsdb[new_lsa_router_id] = new_lsa_links
            modified = True
            
        return modified

    def run_dijkstra(self):
        """
        Computes the Shortest Path Tree (SPT) from this router using Dijkstra's algorithm 
        based on the synchronized LSDB.
        """
        # Distances: { Destination_ID: cost }
        distances = {node: math.inf for node in self.lsdb.keys()}
        distances[self.id] = 0
        
        # Paths: { Destination_ID: [path_node_1, path_node_2, ...] }
        paths = {self.id: [self.id]} 

        # Priority Queue: (cost, router_id)
        priority_queue = [(0, self.id)]

        while priority_queue:
            current_cost, current_node = heapq.heappop(priority_queue)

            # Optimization: If we found a longer path, skip
            if current_cost > distances[current_node]:
                continue

            # Get the link state data for the current node from the LSDB
            if current_node in self.lsdb:
                # Iterate over the neighbors/links advertised by current_node
                for neighbor, link_cost in self.lsdb[current_node].items():
                    new_cost = current_cost + link_cost

                    if new_cost < distances.get(neighbor, math.inf):
                        distances[neighbor] = new_cost
                        
                        # Update path: take the path to current_node and append the neighbor
                        paths[neighbor] = paths[current_node] + [neighbor]
                        
                        heapq.heappush(priority_queue, (new_cost, neighbor))

        # Build the final SPT result { Dest: (Cost, Path) }
        spt = {}
        for dest in self.lsdb.keys():
            if dest in distances:
                spt[dest] = (distances[dest], paths.get(dest, []))
            
        return spt

def simulate_ospf(routers):
    """
    Simulates the OSPF convergence process: LSA exchange (flooding) and SPT calculation.
    """
    print("--- Starting OSPF Simulation (Link State) ---")
    
    # 1. Initialization/Initial LSA Flooding
    initial_lsas = {router_id: router.generate_lsa() for router_id, router in routers.items()}
    
    # In a full simulation, flooding happens until all routers have the same LSDB.
    # Here, we simulate a simple two-stage flooding process to ensure synchronization.
    
    # Stage 1: Routers flood LSAs to their immediate neighbors
    updates_sent = []
    for sender_id, router in routers.items():
        # Get the router's own LSA
        lsa_id, lsa_links = router.generate_lsa()
        
        # Send to all neighbors
        for neighbor_id in router.links.keys():
            updates_sent.append((sender_id, neighbor_id, lsa_id, lsa_links))
            
    # Stage 2: Neighbors process and potentially flood to their neighbors (full synchronization)
    convergence_iterations = 5 # A few iterations ensure full flooding
    
    for iteration in range(1, convergence_iterations + 1):
        network_modified = False
        updates_for_next_round = []

        # Process all received updates from the previous round
        for _, receiver_id, lsa_id, lsa_links in updates_sent:
            receiver = routers[receiver_id]
            
            # Update LSDB
            if receiver.flood_lsa(lsa_id, lsa_links):
                network_modified = True
                
                # If the receiver's LSDB was modified, it needs to flood this new LSA to its own neighbors (except the sender)
                # For simplicity, we just flood to all its direct neighbors again
                for neighbor_id in receiver.links.keys():
                    updates_for_next_round.append((receiver_id, neighbor_id, lsa_id, lsa_links))

        updates_sent = updates_for_next_round
        
        if not network_modified:
            print(f"\n*** Network Converged after {iteration} flooding iterations. LSDBs are synchronized. ***")
            break
            
    # 2. Final SPT Calculation
    print("\n--- Calculating Shortest Path Tree (SPT) for each router ---")
    final_spts = {}
    for router_id, router in sorted(routers.items()):
        spt = router.run_dijkstra()
        final_spts[router_id] = spt
        print_spt(router_id, spt)


    print("\n--- OSPF Observation ---")
    print("OSPF uses Dijkstra's algorithm and link state information, leading to faster convergence.")
    print("The metric (cost) often represents bandwidth or latency, not just hop count.")

# --- Define Network Topology (Task 2, Step 1) ---
# Links: {Router_ID: {Neighbor_ID: cost}}
NETWORK_TOPOLOGY = {
    'A': {'B': 5, 'D': 2, 'C': 1},
    'B': {'A': 5, 'C': 3},
    'C': {'A': 1, 'B': 3, 'D': 2, 'E': 1},
    'D': {'A': 2, 'C': 2},
    'E': {'C': 1}
}

if __name__ == "__main__":
    # Create router objects
    routers = {}
    for router_id, links in NETWORK_TOPOLOGY.items():
        # Ensure bidirectional links have correct costs (OSPF handles this naturally)
        routers[router_id] = OSPFRouter(router_id, links)

    # Run the simulation
    simulate_ospf(routers)
