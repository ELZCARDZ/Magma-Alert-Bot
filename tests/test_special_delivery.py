import sys
import os
import unittest
from unittest.mock import patch, MagicMock
from bs4 import BeautifulSoup

# Add parent directory to path to import magma_signal
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import magma_signal

class TestSpecialDeliveryDetection(unittest.TestCase):
    """Test case for Special Delivery Box detection"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Create a sample HTML for a Special Delivery Box product
        self.special_delivery_html = """
        <div class="product-item" data-product-id="special-delivery-123">
            <div class="product-info">
                <h3 class="product-name">
                    <a href="/products/special-delivery-box">Special Delivery Box</a>
                </h3>
                <div class="product-price">$39.99</div>
                <div class="product-image">
                    <img src="/images/special-delivery-box.jpg" alt="Special Delivery Box">
                </div>
                <div class="product-sku">SKU: 123456</div>
                <div class="product-stock">In Stock</div>
            </div>
        </div>
        """
        self.soup = BeautifulSoup(self.special_delivery_html, 'html.parser')
        self.product_item = self.soup.select_one('.product-item')
        
    @patch('requests.get')
    def test_special_releases_section_checked(self, mock_get):
        """Test that the special releases section is checked for TCG products"""
        # Mock the main TCG category response
        main_response = MagicMock()
        main_response.status_code = 200
        main_response.text = "<html><body><div class='product-item'></div></body></html>"
        
        # Mock the special releases response with our Special Delivery Box
        special_response = MagicMock()
        special_response.status_code = 200
        special_response.text = self.special_delivery_html
        
        # Configure the mock to return different responses for different URLs
        def get_side_effect(url, headers):
            if "special-releases" in url:
                return special_response
            return main_response
            
        mock_get.side_effect = get_side_effect
        
        # Call the get_products function
        products = magma_signal.get_products("TCG")
        
        # Verify that the Special Delivery Box was found
        self.assertIn("special-delivery-123", products)
        self.assertEqual(products["special-delivery-123"]["name"], "Special Delivery Box")
        
    def test_box_detection_in_product_name(self):
        """Test that products with 'box' in the name are properly processed"""
        # Process a single product item
        products = {}
        products = magma_signal.process_product_items([self.product_item], products, "TCG")
        
        # Verify the product was processed correctly
        self.assertIn("special-delivery-123", products)
        self.assertEqual(products["special-delivery-123"]["name"], "Special Delivery Box")
        
if __name__ == "__main__":
    unittest.main()