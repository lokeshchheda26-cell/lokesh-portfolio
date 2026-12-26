package dev.lokesh.inventory;

import jakarta.persistence.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;

@SpringBootApplication
public class InventoryApplication {
    public static void main(String[] args) { SpringApplication.run(InventoryApplication.class, args); }
}

@Entity
class Product {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) Long id;
    @Column(nullable = false, unique = true) String sku;
    @Column(nullable = false) String name;
    @Column(nullable = false, precision = 12, scale = 2) BigDecimal unitPrice;
    @Column(nullable = false) int quantity;
    @Version Long version;
    protected Product() {}
    Product(String sku, String name, BigDecimal unitPrice, int quantity) {
        this.sku=sku; this.name=name; this.unitPrice=unitPrice; this.quantity=quantity;
    }
}

interface ProductRepository extends JpaRepository<Product, Long> {
    boolean existsBySku(String sku);
}

record ProductRequest(@NotBlank @Size(max=40) String sku,
                      @NotBlank @Size(max=120) String name,
                      @NotNull @DecimalMin("0.01") BigDecimal unitPrice,
                      @Min(0) int quantity) {}
record ProductView(Long id, String sku, String name, BigDecimal unitPrice, int quantity, Long version) {
    static ProductView of(Product p) { return new ProductView(p.id,p.sku,p.name,p.unitPrice,p.quantity,p.version); }
}
record StockRequest(@Min(1) int quantity) {}
record OrderLineRequest(@NotNull Long productId, @Min(1) int quantity) {}
record OrderRequest(@NotEmpty List<@Valid OrderLineRequest> lines) {}
record OrderLineView(Long productId, String sku, int quantity, BigDecimal unitPrice, BigDecimal lineTotal) {}
record OrderView(String orderId, Instant createdAt, BigDecimal total, List<OrderLineView> lines) {}

@Service
class InventoryService {
    private final ProductRepository products;
    InventoryService(ProductRepository products) { this.products=products; }
    @Transactional
    ProductView create(ProductRequest r) {
        if (products.existsBySku(r.sku())) throw new ResponseStatusException(HttpStatus.CONFLICT,"SKU already exists");
        return ProductView.of(products.save(new Product(r.sku(),r.name(),r.unitPrice(),r.quantity())));
    }
    ProductView get(long id) { return ProductView.of(find(id)); }
    List<ProductView> list() { return products.findAll().stream().map(ProductView::of).toList(); }
    @Transactional
    ProductView adjust(long id, int delta) {
        Product p=find(id); int next=p.quantity+delta;
        if (next<0) throw new ResponseStatusException(HttpStatus.CONFLICT,"Insufficient stock");
        p.quantity=next; return ProductView.of(products.save(p));
    }
    @Transactional
    OrderView order(OrderRequest request) {
        // Validate every line before changing inventory so an invalid order cannot partially deduct stock.
        var selected=request.lines().stream().map(line -> {
            Product p=find(line.productId());
            if (p.quantity<line.quantity()) throw new ResponseStatusException(HttpStatus.CONFLICT,"Insufficient stock for SKU "+p.sku);
            return new Object[]{p,line};
        }).toList();
        var result=new java.util.ArrayList<OrderLineView>(); BigDecimal total=BigDecimal.ZERO;
        for (Object[] pair:selected) {
            Product p=(Product)pair[0]; OrderLineRequest line=(OrderLineRequest)pair[1];
            p.quantity-=line.quantity(); products.save(p);
            BigDecimal amount=p.unitPrice.multiply(BigDecimal.valueOf(line.quantity())); total=total.add(amount);
            result.add(new OrderLineView(p.id,p.sku,line.quantity(),p.unitPrice,amount));
        }
        return new OrderView(java.util.UUID.randomUUID().toString(),Instant.now(),total,List.copyOf(result));
    }
    private Product find(long id) { return products.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,"Product not found")); }
}

@RestController
@RequestMapping("/api")
class InventoryController {
    private final InventoryService service;
    InventoryController(InventoryService service) { this.service=service; }
    @PostMapping("/products") @ResponseStatus(HttpStatus.CREATED)
    ProductView create(@Valid @RequestBody ProductRequest request) { return service.create(request); }
    @GetMapping("/products") List<ProductView> list() { return service.list(); }
    @GetMapping("/products/{id}") ProductView get(@PathVariable long id) { return service.get(id); }
    @PostMapping("/products/{id}/stock") ProductView stock(@PathVariable long id,@Valid @RequestBody StockRequest request) { return service.adjust(id,request.quantity()); }
    @PostMapping("/products/{id}/stock/reduce") ProductView reduce(@PathVariable long id,@Valid @RequestBody StockRequest request) { return service.adjust(id,-request.quantity()); }
    @PostMapping("/orders") @ResponseStatus(HttpStatus.CREATED) OrderView order(@Valid @RequestBody OrderRequest request) { return service.order(request); }
}
