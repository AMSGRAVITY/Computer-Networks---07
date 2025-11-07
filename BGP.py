import copy

# Helper function for pretty printing
def print_routing_table(as_id, table):
    """Displays the BGP routing table for a given AS/Router."""
    print(f"\n--- BGP Routing Table for AS {as_id} ---")
    print("Destination Network | Next Hop (Neighbor AS) | AS Path")
    print("--------------------|------------------------|------------------")
    for dest, route in sorted(table.items()):
        path_str = " -> ".join(map(str, route['as_path']))
        print(f"       {dest}         |          {route['next_hop']}         | {path_str}")
    print("-----------------------------------------------------")


class BGPAS:
    """Represents an Autonomous System (AS) running simplified BGP."""
    def __init__(self, as_id, neighbors, advertised_networks):
        self.id = as_id
        # { Neighbor_AS_ID: 'relationship' (simplified for now) }
        self.neighbors = neighbors
        # { Network_ID: {'next_hop': Neighbor_AS_ID, 'as_path': [AS_IDs]} }
        self.routing_table = {} 
        # Networks originated by this AS
        self.advertised_networks = advertised_networks 
        self.initialize_table()

    def initialize_table(self):
        """Initializes routes for networks originated by this AS."""
        for network in self.advertised_networks:
            self.routing_table[network] = {
                'next_hop': None,          # Direct connection (internal)
                'as_path': [self.id]       # Only the local AS in the path
            }
    
    def get_updates(self):
        """Generates BGP UPDATE messages for all current best routes."""
        updates = {}
        # For each destination network, advertise the route learned by this AS
        for network, route in self.routing_table.items():
            # Prepend local AS to the path before advertising
            new_path = [self.id] + route['as_path']
            updates[network] = {
                'as_path': new_path
            }
        return updates

    def process_updates(self, neighbor_as_id, neighbor_updates):
        """
        Processes BGP UPDATE messages from a neighbor AS.
        BGP primary path selection is based on AS Path Length (shortest is best).
        Returns True if the table was modified.
        """
        modified = False
        local_as_id = self.id

        for network, advertised_route in neighbor_updates.items():
            
            advertised_path = advertised_route['as_path']
            
            # --- BGP Loop Prevention (Task 3, Step 4) ---
            # Discard routes containing the local AS number in the path
            if local_as_id in advertised_path:
                # print(f"AS {local_as_id}: Loop detected for {network} via {neighbor_as_id}. Path: {advertised_path}")
                continue

            # --- Route Selection (Task 3, Step 2) ---
            advertised_path_length = len(advertised_path)
            
            current_route = self.routing_table.get(network)

            if current_route is None:
                # 1. New route: Accept it
                self.routing_table[network] = {
                    'next_hop': neighbor_as_id,
                    'as_path': advertised_path
                }
                modified = True
            else:
                current_path_length = len(current_route['as_path'])
                
                # Check for a better path (shortest AS Path length is the primary factor here)
                if advertised_path_length < current_path_length:
                    # 2. Shorter path found: Replace the current route
                    self.routing_table[network] = {
                        'next_hop': neighbor_as_id,
                        'as_path': advertised_path
                    }
                    modified = True
                elif advertised_path_length == current_path_length:
                    # 3. Tie-breaker (simplified: prefer lower neighbor AS ID)
                    current_next_hop = current_route['next_hop']
                    
                    # Note: We only tie-break if the current route was *not* self-originated
                    if current_next_hop is not None and neighbor_as_id < current_next_hop:
                         self.routing_table[network] = {
                            'next_hop': neighbor_as_id,
                            'as_path': advertised_path
                        }
                         modified = True

        return modified


def simulate_bgp(routers):
    """
    Simulates the BGP path vector convergence process.
    """
    print("--- Starting BGP Simulation (Path Vector) ---")
    
    # BGP convergence is usually slower, but we limit iterations for simulation
    max_iterations = 10 
    
    for iteration in range(1, max_iterations):
        print(f"\n======== BGP Iteration {iteration} ========")
        updates_sent = []
        
        # Phase 1: Routers generate and send updates
        for as_id, router in routers.items():
            updates = router.get_updates()
            
            # Send this update to all direct neighbors
            for neighbor_id in router.neighbors:
                updates_sent.append((as_id, neighbor_id, updates))

        # Phase 2: Routers process received updates
        network_modified = False
        for sender_id, receiver_id, updates in updates_sent:
            receiver = routers[receiver_id]
            
            # Process the update and check if the receiver's table changed
            if receiver.process_updates(sender_id, updates):
                network_modified = True
                
        # After all updates are processed, check for convergence
        if not network_modified:
            print("\n*** Network Converged! No changes in routing tables. ***")
            break
        
    else:
        print(f"\n*** Simulation finished after max {max_iterations} iterations. ***")

    # Final routing tables
    print("\n==============================================")
    print("===== FINAL ROUTING TABLES AFTER BGP CONVERGENCE =====")
    for as_id, router in sorted(routers.items()):
        print_routing_table(as_id, router.routing_table)
    print("==============================================")
    
# --- Define AS-level Topology (Task 3, Step 1) ---
# Adjacency list: {AS_ID: [Neighbor_AS_ID_1, Neighbor_AS_ID_2, ...]}
AS_TOPOLOGY = {
    100: [200, 300, 400],
    200: [100, 300],
    300: [100, 200, 400],
    400: [100, 300]
}

# Networks originated by each AS
AS_NETWORKS = {
    100: ["10.0.0.0/8"],
    200: ["20.0.0.0/8"],
    300: [],
    400: ["30.0.0.0/8"]
}

if __name__ == "__main__":
    # Create AS/Router objects
    routers = {}
    for as_id in AS_TOPOLOGY:
        routers[as_id] = BGPAS(
            as_id, 
            AS_TOPOLOGY[as_id], 
            AS_NETWORKS.get(as_id, [])
        )

    # Run the simulation
    simulate_bgp(routers)

    print("\n--- BGP Observation ---")
    print("BGP uses Path Vector routing; the AS Path is the key metric.")
    print("Routes are selected based on the shortest path vector (shortest AS Path length).")
    print("The primary loop prevention mechanism is discarding routes that contain the local AS in the path.")
