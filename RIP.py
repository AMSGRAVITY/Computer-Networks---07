import copy

# Helper function to print a router's table neatly
def print_routing_table(router_id, table):
    print(f"\n--- Routing Table for Router {router_id} ---")
    print("Destination | Distance (Hops) | Next Hop")
    print("------------|-----------------|----------")
    for dest, route in sorted(table.items()):
        # RIP has a max hop count of 15; 16 is unreachable
        distance = route['distance']
        next_hop = route['next_hop'] if route['next_hop'] is not None else '-'

        # Format output
        distance_str = str(distance) if distance <= 15 else 'Inf (16)'
        print(f"    {dest}       |       {distance_str.ljust(6)}      | {next_hop}")
    print("--------------------------------------")


class Router:
    """Represents a router in the network for RIP simulation."""
    def __init__(self, router_id, neighbors):
        self.id = router_id
        self.routing_table = {}
        # { Neighbor_ID: link_cost (hops) }
        self.neighbors = neighbors
        self.initialize_table()

    def initialize_table(self):
        """Initializes the distance vector based on directly connected neighbors."""
        # Cost to self is '0'
        self.routing_table[self.id] = {'distance': 0, 'next_hop': None}
        
        # Initial costs to direct neighbors (1 hop away)
        for neighbor_id in self.neighbors:
            # RIP uses hop count, so cost to neighbor is 1
            self.routing_table[neighbor_id] = {'distance': 1, 'next_hop': neighbor_id}
            
        # Initialize all other potential destinations as unreachable (16 hops)

    def send_update(self):
        """Returns a copy of the current routing table to be sent to neighbors."""
        return copy.deepcopy(self.routing_table)

    def receive_update(self, neighbor_id, neighbor_table):
        """
        Processes a routing update from a neighbor using the Bellman-Ford equation.
        Returns True if the table was modified (a better route was found).
        """
        modified = False
        
        # RIP metric is hop count, so cost to neighbor is always 1 hop
        cost_to_neighbor = 1 

        for dest, neighbor_route in neighbor_table.items():
            # Rule: Don't consider routes advertised with 'unreachable' metric (16)
            if neighbor_route['distance'] >= 16:
                continue
            
            # Distance reported by neighbor is neighbor_route['distance']
            distance_through_neighbor = neighbor_route['distance'] + cost_to_neighbor

            

            # 1. Check if the destination is new OR if a better path is found
            current_distance = self.routing_table.get(dest, {'distance': 16})['distance']

            if distance_through_neighbor < current_distance:
                # Found a shorter path! Update the route.
                self.routing_table[dest] = {
                    'distance': distance_through_neighbor,
                    'next_hop': neighbor_id
                }
                modified = True

            # Simplified Split Horizon: If we are updating a path that *we* learned from this neighbor,
            # we must accept the new path to prevent loops/maintain consistency.
            if self.routing_table.get(dest, {}).get('next_hop') == neighbor_id:
                # If neighbor's advertised distance changed (e.g., increased due to failure)
                # This logic is critical for convergence when links fail.
                if distance_through_neighbor != current_distance:
                    self.routing_table[dest] = {
                        'distance': distance_through_neighbor,
                        'next_hop': neighbor_id
                    }
                    modified = True


        # Ensure the current router is always in its own table
        if self.id not in self.routing_table or self.routing_table[self.id]['distance'] != 0:
             self.routing_table[self.id] = {'distance': 0, 'next_hop': None}
             modified = True
             
        # Apply maximum hop count limit (15)
        for dest in list(self.routing_table.keys()):
            if self.routing_table[dest]['distance'] > 15:
                self.routing_table[dest] = {'distance': 16, 'next_hop': self.routing_table[dest]['next_hop']}
                
        return modified


def simulate_rip(routers):
    """
    Simulates the RIP convergence process.
    :param routers: A dictionary of Router objects {id: Router_object}
    """
    print("--- Starting RIP Simulation (Distance Vector) ---")
    
    # Ensure all nodes in the network are known initially for table initialization
    all_nodes = set(routers.keys())
    for router in routers.values():
        for node in all_nodes:
            if node not in router.routing_table:
                # Set initial distance to unknown nodes to unreachable (16)
                router.routing_table[node] = {'distance': 16, 'next_hop': None}


    # Main simulation loop
    max_iterations = len(routers) + 10 # Convergence should happen quickly
    for iteration in range(1, max_iterations):
        print(f"\n======== Iteration {iteration} ========")
        updates_sent = []
        
        # Phase 1: Routers send updates to their neighbors
        for router_id, router in routers.items():
            update = router.send_update()
            # Send this update to all direct neighbors
            for neighbor_id in router.neighbors:
                updates_sent.append((router_id, neighbor_id, update))

        # Phase 2: Routers process received updates
        network_modified = False
        for sender_id, receiver_id, update in updates_sent:
            receiver = routers[receiver_id]
            
            # Process the update and check if the receiver's table changed
            if receiver.receive_update(sender_id, update):
                network_modified = True
                
        # After all updates are processed, check for convergence
        if not network_modified:
            print("\n*** Network Converged! No changes in routing tables. ***")
            break
        
        # Optional: Print tables after each major iteration
        if iteration % 2 == 0:
             for router_id, router in sorted(routers.items()):
                 print_routing_table(router_id, router.routing_table)

    else:
        print(f"\n*** Simulation finished after max {max_iterations} iterations. Check for potential issues (count-to-infinity). ***")

    # Final routing tables
    print("\n==============================================")
    print("===== FINAL ROUTING TABLES AFTER RIP CONVERGENCE =====")
    for router_id, router in sorted(routers.items()):
        print_routing_table(router_id, router.routing_table)
    print("==============================================")

# Adjacency list: {Router_ID: [Neighbor_ID_1, Neighbor_ID_2, ...]}
NETWORK_TOPOLOGY = {
    'A': ['B', 'C', 'D'],
    'B': ['A', 'C'],
    'C': ['A', 'B', 'D', 'E'],
    'D': ['A', 'C'],
    'E': ['C']
}

if __name__ == "__main__":
    # Create router objects
    routers = {}
    for router_id, neighbors in NETWORK_TOPOLOGY.items():
        routers[router_id] = Router(router_id, neighbors)

    # Run the simulation
    simulate_rip(routers)

    print("\n--- RIP Convergence Observation ---")
    print("The Bellman-Ford principle ensures shortest path convergence.")
    print("Max hop count in RIP protocol is 15. Routes with distance 16 are unreachable.")
