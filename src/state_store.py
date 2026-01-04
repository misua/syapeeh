"""State management for product availability tracking."""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass, asdict
import os
import tempfile


logger = logging.getLogger(__name__)


@dataclass
class ProductState:
    """State information for a monitored product."""
    item_id: str
    shop_id: str
    name: str
    status: str  # "available" or "sold_out"
    last_check: str  # ISO format timestamp
    last_available: Optional[str] = None  # ISO format timestamp
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "ProductState":
        """Create from dictionary."""
        return cls(**data)


class StateStore:
    """Persistent state storage for product monitoring."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.state: Dict[str, ProductState] = {}
        self.last_updated: Optional[datetime] = None
        self._load_state()
    
    def _load_state(self):
        """Load state from JSON file."""
        if not self.file_path.exists():
            logger.info(f"State file not found, creating new: {self.file_path}")
            self.state = {}
            self.last_updated = datetime.now()
            self._save_state()
            return
        
        try:
            with open(self.file_path, 'r') as f:
                data = json.load(f)
                
            self.last_updated = datetime.fromisoformat(data.get("last_updated", datetime.now().isoformat()))
            
            for key, product_data in data.get("products", {}).items():
                self.state[key] = ProductState.from_dict(product_data)
            
            logger.info(f"Loaded state for {len(self.state)} products")
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in state file: {e}")
            self.state = {}
            self.last_updated = datetime.now()
        except Exception as e:
            logger.error(f"Error loading state file: {e}")
            self.state = {}
            self.last_updated = datetime.now()
    
    def _save_state(self):
        """Save state to JSON file atomically."""
        try:
            self.last_updated = datetime.now()
            
            data = {
                "last_updated": self.last_updated.isoformat(),
                "products": {
                    key: state.to_dict() for key, state in self.state.items()
                }
            }
            
            # Write to temporary file first
            temp_fd, temp_path = tempfile.mkstemp(
                dir=self.file_path.parent,
                prefix=".tmp_",
                suffix=".json"
            )
            
            try:
                with os.fdopen(temp_fd, 'w') as f:
                    json.dump(data, f, indent=2)
                
                # Atomic rename
                os.replace(temp_path, self.file_path)
                logger.debug(f"State saved successfully")
            except Exception as e:
                # Clean up temp file on error
                try:
                    os.unlink(temp_path)
                except:
                    pass
                raise e
                
        except Exception as e:
            logger.error(f"Failed to save state: {e}")
            raise
    
    def get_product_state(self, shop_id: str, item_id: str) -> Optional[ProductState]:
        """Get state for a specific product."""
        key = f"{shop_id}_{item_id}"
        return self.state.get(key)
    
    def update_product_state(
        self,
        shop_id: str,
        item_id: str,
        name: str,
        status: str
    ) -> bool:
        """
        Update product state and save.
        
        Returns:
            True if state changed from sold_out to available, False otherwise
        """
        key = f"{shop_id}_{item_id}"
        current_time = datetime.now().isoformat()
        
        previous_state = self.state.get(key)
        
        # Create or update state
        new_state = ProductState(
            item_id=item_id,
            shop_id=shop_id,
            name=name,
            status=status,
            last_check=current_time,
            last_available=current_time if status == "available" else (
                previous_state.last_available if previous_state else None
            )
        )
        
        # Check if this is a state change from sold_out to available
        state_changed = (
            previous_state is not None and
            previous_state.status == "sold_out" and
            status == "available"
        )
        
        self.state[key] = new_state
        self._save_state()
        
        if state_changed:
            logger.info(f"State change detected for {name}: sold_out -> available")
        else:
            logger.debug(f"State updated for {name}: {status}")
        
        return state_changed
    
    def get_all_products(self) -> Dict[str, ProductState]:
        """Get all product states."""
        return self.state.copy()
