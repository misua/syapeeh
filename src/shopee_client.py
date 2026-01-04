"""Shopee API client for fetching product information."""
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import httpx
from time import sleep


logger = logging.getLogger(__name__)


@dataclass
class ProductModel:
    """Product variant/model information."""
    model_id: int
    name: str
    stock: int


@dataclass
class ProductData:
    """Product data from Shopee API."""
    item_id: str
    shop_id: str
    name: str
    stock: int
    models: List[ProductModel]
    
    @property
    def total_stock(self) -> int:
        """Calculate total available stock across all variants."""
        if self.models:
            return self.stock + sum(model.stock for model in self.models)
        return self.stock
    
    @property
    def is_available(self) -> bool:
        """Check if product has any stock available."""
        return self.total_stock > 0


class ProductNotFoundError(Exception):
    """Product not found in Shopee."""
    pass


class ShopeeAPIError(Exception):
    """General Shopee API error."""
    pass


class ShopeeClient:
    """Client for interacting with Shopee's public API."""
    
    def __init__(self, base_url: str = "https://shopee.ph", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers=self._get_headers(),
            cookies={"SPC_EC": "placeholder"}  # Session cookie
        )
        
    def _get_headers(self) -> Dict[str, str]:
        """Get browser-like headers to avoid bot detection."""
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Referer": f"{self.base_url}/",
            "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "x-api-source": "pc",
            "x-requested-with": "XMLHttpRequest",
            "x-shopee-language": "en",
            "Connection": "keep-alive",
        }
    
    def get_product_details(self, shop_id: str, item_id: str) -> ProductData:
        """
        Fetch product details from Shopee API.
        
        Args:
            shop_id: Shopee shop ID
            item_id: Product item ID
            
        Returns:
            ProductData with stock information
            
        Raises:
            ProductNotFoundError: Product doesn't exist
            ShopeeAPIError: API request failed
        """
        # Try v4 API first
        url = f"{self.base_url}/api/v4/item/get"
        params = {"shopid": shop_id, "itemid": item_id}
        
        try:
            response = self._make_request_with_retry(url, params)
            return self._parse_response(response, shop_id, item_id)
        except ShopeeAPIError as e:
            # If v4 fails with 403, try alternative v2 endpoint
            if "403" in str(e):
                logger.warning(f"v4 API blocked, trying v2 endpoint...")
                url_v2 = f"{self.base_url}/api/v2/item/get"
                try:
                    response = self._make_request_with_retry(url_v2, params)
                    return self._parse_response(response, shop_id, item_id)
                except Exception:
                    pass
            raise
        except ProductNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to fetch product {item_id}: {e}")
            raise ShopeeAPIError(f"API request failed: {e}") from e
    
    def _make_request_with_retry(
        self, url: str, params: Dict[str, str], max_retries: int = 3
    ) -> Dict[str, Any]:
        """Make HTTP request with exponential backoff retry."""
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.debug(f"Fetching {url} (attempt {attempt + 1}/{max_retries})")
                response = self.client.get(url, params=params)
                
                if response.status_code == 404:
                    raise ProductNotFoundError(f"Product not found: {params}")
                
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    logger.warning(f"Rate limited, waiting {retry_after}s")
                    sleep(retry_after)
                    continue
                
                if response.status_code >= 500:
                    wait_time = 2 ** attempt
                    logger.warning(f"Server error {response.status_code}, retrying in {wait_time}s")
                    sleep(wait_time)
                    continue
                
                response.raise_for_status()
                return response.json()
                
            except httpx.TimeoutException as e:
                wait_time = 2 ** attempt
                logger.warning(f"Request timeout, retrying in {wait_time}s")
                last_error = e
                if attempt < max_retries - 1:
                    sleep(wait_time)
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 400 and e.response.status_code < 500:
                    raise
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    sleep(wait_time)
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    sleep(wait_time)
        
        raise ShopeeAPIError(f"Max retries exceeded") from last_error
    
    def _parse_response(
        self, data: Dict[str, Any], shop_id: str, item_id: str
    ) -> ProductData:
        """Parse Shopee API response."""
        try:
            if "error" in data and data["error"]:
                raise ShopeeAPIError(f"API error: {data.get('error_msg', 'Unknown error')}")
            
            item = data.get("data", {})
            if not item:
                raise ProductNotFoundError(f"No data for item {item_id}")
            
            # Parse product models/variants
            models = []
            for model_data in item.get("models", []):
                models.append(ProductModel(
                    model_id=model_data.get("modelid", 0),
                    name=model_data.get("name", ""),
                    stock=model_data.get("stock", 0)
                ))
            
            return ProductData(
                item_id=str(item.get("itemid", item_id)),
                shop_id=str(item.get("shopid", shop_id)),
                name=item.get("name", "Unknown"),
                stock=item.get("stock", 0),
                models=models
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.error(f"Failed to parse response: {e}")
            raise ShopeeAPIError(f"Invalid response format") from e
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
